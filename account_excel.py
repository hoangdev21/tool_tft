"""Excel import and filtered exports for the local account manager."""
from contextlib import closing
from datetime import datetime
from pathlib import Path
import posixpath
import re
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from zipfile import ZipFile

from roster import history_db, import_accounts


class WorkbookError(ValueError):
    """Validation failure safe to display without including a cell value."""


_BUILTIN_FORMATS = {
    0: "General",
    1: "0",
    49: "@",
}


def _local_name(tag):
    return tag.rsplit("}", 1)[-1]


def _col_index(ref):
    col = 0
    for ch in ref:
        if "A" <= ch <= "Z":
            col = col * 26 + (ord(ch) - 64)
        elif "a" <= ch <= "z":
            col = col * 26 + (ord(ch) - 96)
        else:
            break
    return col


def _extract_rich_text(elem):
    parts = []
    for child in elem:
        name = _local_name(child.tag)
        if name == "t" and child.text:
            parts.append(child.text)
        elif name == "r":
            for sub in child:
                if _local_name(sub.tag) == "t" and sub.text:
                    parts.append(sub.text)
    return "".join(parts)


def _load_shared_strings(archive):
    if "xl/sharedStrings.xml" not in archive.namelist():
        return []
    strings = []
    with archive.open("xl/sharedStrings.xml") as stream:
        for _, elem in ET.iterparse(stream, events=("end",)):
            if _local_name(elem.tag) == "si":
                strings.append(_extract_rich_text(elem))
                elem.clear()
    return strings


def _load_styles(archive):
    if "xl/styles.xml" not in archive.namelist():
        return []
    with archive.open("xl/styles.xml") as stream:
        root = ET.parse(stream).getroot()
    custom = dict(_BUILTIN_FORMATS)
    for elem in root.iter():
        if _local_name(elem.tag) == "numFmt":
            num_id = elem.attrib.get("numFmtId")
            code = elem.attrib.get("formatCode")
            if num_id is not None and num_id.isdigit() and code is not None:
                custom[int(num_id)] = code
    xf_formats = []
    for elem in root:
        if _local_name(elem.tag) == "cellXfs":
            for xf in elem:
                if _local_name(xf.tag) == "xf":
                    num_id = xf.attrib.get("numFmtId", "0")
                    fmt = custom.get(int(num_id), "") if num_id.isdigit() else ""
                    xf_formats.append(fmt)
            break
    return xf_formats


def _visible_sheets(archive):
    rels = {}
    if "xl/_rels/workbook.xml.rels" in archive.namelist():
        with archive.open("xl/_rels/workbook.xml.rels") as stream:
            for elem in ET.parse(stream).getroot():
                if _local_name(elem.tag) == "Relationship":
                    rid = elem.attrib.get("Id")
                    target = elem.attrib.get("Target")
                    if rid and target:
                        if target.startswith("/"):
                            norm = posixpath.normpath(target.lstrip("/"))
                        elif target.startswith("xl/"):
                            norm = posixpath.normpath(target)
                        else:
                            norm = posixpath.normpath(posixpath.join("xl", target))
                        rels[rid] = norm
    sheets = []
    with archive.open("xl/workbook.xml") as stream:
        root = ET.parse(stream).getroot()
    for elem in root.iter():
        if _local_name(elem.tag) == "sheet":
            if elem.attrib.get("state", "visible") != "visible":
                continue
            title = elem.attrib.get("name", "Sheet")
            rid = next((v for k, v in elem.attrib.items() if _local_name(k) == "id"), None)
            target = rels.get(rid)
            if target and target in archive.namelist():
                sheets.append((title, target))
    return sheets


def _cell_text(cell, shared_strings, xf_formats):
    if cell is None:
        return ""
    for child in cell:
        if _local_name(child.tag) == "f":
            raise WorkbookError("Có lỗi hoặc công thức. Hãy lưu giá trị dưới dạng Text.")
    ctype = cell.attrib.get("t", "n")
    if ctype == "e":
        raise WorkbookError("Có lỗi hoặc công thức. Hãy lưu giá trị dưới dạng Text.")
    if ctype == "s":
        v_elem = next((c for c in cell if _local_name(c.tag) == "v"), None)
        if v_elem is None or v_elem.text is None:
            return ""
        idx = int(v_elem.text)
        return shared_strings[idx]
    if ctype == "inlineStr":
        is_elem = next((c for c in cell if _local_name(c.tag) == "is"), None)
        return _extract_rich_text(is_elem) if is_elem is not None else ""
    if ctype == "str":
        v_elem = next((c for c in cell if _local_name(c.tag) == "v"), None)
        return v_elem.text or "" if v_elem is not None else ""
    if ctype == "b":
        raise WorkbookError("Định dạng có thể làm sai dữ liệu. Hãy lưu ô dưới dạng Text.")
    if ctype == "n":
        v_elem = next((c for c in cell if _local_name(c.tag) == "v"), None)
        if v_elem is None or not v_elem.text:
            return ""
        raw = v_elem.text.strip()
        if not any(ch in raw for ch in (".", "e", "E")):
            try:
                value = int(raw)
            except ValueError:
                value = None
            if value is not None and 0 <= value < 10**15:
                s_attr = cell.attrib.get("s")
                fmt = xf_formats[int(s_attr)] if s_attr and s_attr.isdigit() and int(s_attr) < len(xf_formats) else "General"
                if fmt == "General" or fmt == "@":
                    return str(value)
                if re.fullmatch("0+", fmt):
                    return str(value).zfill(len(fmt))
        raise WorkbookError("Định dạng có thể làm sai dữ liệu. Hãy lưu ô dưới dạng Text.")
    raise WorkbookError("Định dạng có thể làm sai dữ liệu. Hãy lưu ô dưới dạng Text.")


def _read_sheet_xml(archive, title, target, shared_strings, xf_formats):
    first = True
    row_num = 0
    with archive.open(target) as stream:
        for _, elem in ET.iterparse(stream, events=("end",)):
            if _local_name(elem.tag) != "row":
                continue
            r_attr = elem.attrib.get("r")
            row_num = int(r_attr) if r_attr and r_attr.isdigit() else row_num + 1
            col_a = col_b = None
            seq_col = 0
            for c in elem:
                if _local_name(c.tag) != "c":
                    continue
                ref = c.attrib.get("r")
                col = _col_index(ref) if ref else seq_col + 1
                seq_col = col
                if col == 1:
                    col_a = c
                elif col == 2:
                    col_b = c
            try:
                name = _cell_text(col_a, shared_strings, xf_formats)
                password = _cell_text(col_b, shared_strings, xf_formats)
                if not name and not password:
                    elem.clear()
                    continue
                if first:
                    first = False
                    if (name.strip().casefold() in {"tài khoản", "tên tài khoản", "tai khoan", "account", "username", "user", "login"}
                            and password.strip().casefold() in {"mật khẩu", "mat khau", "password", "pass", "mật khẩu (ẩn)"}):
                        elem.clear()
                        continue
                if not name.strip():
                    raise WorkbookError("Thiếu tài khoản ở cột A.")
                if name != name.strip() or not name.isprintable():
                    raise WorkbookError("Kiểm tra khoảng trắng hoặc ký tự ẩn ở cột A.")
                if not password:
                    raise WorkbookError("Thiếu mật khẩu ở cột B.")
                yield name, password
            except WorkbookError as exc:
                raise WorkbookError(f"{title}, dòng {row_num}. {exc}") from None
            finally:
                elem.clear()


def import_workbook(path):
    try:
        with ZipFile(path) as archive:
            if sum(entry.file_size for entry in archive.infolist()) > 128*1024*1024:
                raise WorkbookError("File quá lớn. Hãy chia thành các file nhỏ hơn.")
            shared_strings = _load_shared_strings(archive)
            xf_formats = _load_styles(archive)
            records = [item for title, target in _visible_sheets(archive)
                       for item in _read_sheet_xml(archive, title, target, shared_strings, xf_formats)]
    except WorkbookError:
        raise
    except Exception:
        raise WorkbookError("Không mở được file. Hãy chọn file .xlsx hợp lệ, không khóa bằng mật khẩu.") from None
    if not records:
        raise WorkbookError("Không thấy dữ liệu ở hai cột A và B của các trang tính đang hiện.")
    return import_accounts(records)


def _col_letter(idx):
    out = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        out = chr(65 + rem) + out
    return out


def _excel_serial(dt):
    return (dt - datetime(1899, 12, 30)).total_seconds() / 86400.0


def _write_xlsx_stdlib(destination, headings, export_rows):
    def cell_xml(row_idx, col_idx, value, style_idx):
        ref = f"{_col_letter(col_idx)}{row_idx}"
        if value is None:
            return f'<c r="{ref}" s="{style_idx}"/>'
        if isinstance(value, datetime):
            return f'<c r="{ref}" s="{style_idx}"><v>{_excel_serial(value)}</v></c>'
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return f'<c r="{ref}" s="{style_idx}"><v>{value}</v></c>'
        text = escape(str(value))
        return f'<c r="{ref}" t="inlineStr" s="{style_idx}"><is><t xml:space="preserve">{text}</t></is></c>'

    rows_xml = [
        '<row r="1" ht="26" customHeight="1">'
        + "".join(cell_xml(1, j, h, 1) for j, h in enumerate(headings, 1))
        + "</row>"
    ]
    for i, (values, done) in enumerate(export_rows, 2):
        even = i % 2 == 0
        cells = []
        for j, value in enumerate(values, 1):
            if j == 7 and done:
                style = 8 if even else 7
            elif j == 8:
                style = 6 if even else 3
            elif isinstance(value, str):
                style = 5 if even else 2
            else:
                style = 4 if even else 0
            cells.append(cell_xml(i, j, value, style))
        rows_xml.append(f'<row r="{i}">{"".join(cells)}</row>')

    last_ref = f"I{len(export_rows) + 1}"
    cols_xml = "".join(
        f'<col min="{j}" max="{j}" width="{w}" customWidth="1"/>'
        for j, w in enumerate((28, 28, 24, 14, 14, 14, 24, 24, 16), 1)
    )
    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetViews><sheetView workbookViewId="0" showGridLines="0">'
        '<pane xSplit="1" ySplit="1" topLeftCell="B2" activePane="bottomRight" state="frozen"/>'
        '</sheetView></sheetViews>'
        f'<cols>{cols_xml}</cols>'
        f'<sheetData>{"".join(rows_xml)}</sheetData>'
        f'<autoFilter ref="A1:{last_ref}"/>'
        '</worksheet>'
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<numFmts count="1"><numFmt numFmtId="164" formatCode="dd/mm/yyyy hh:mm:ss"/></numFmts>'
        '<fonts count="3">'
        '<font><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><color rgb="FF00745D"/><name val="Calibri"/></font>'
        '</fonts>'
        '<fills count="4">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FF15364B"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFEDF5FA"/></patternFill></fill>'
        '</fills>'
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="9">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment vertical="center"/></xf>'
        '<xf numFmtId="49" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
        '<xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
        '<xf numFmtId="0" fontId="0" fillId="3" borderId="0" xfId="0" applyFill="1"/>'
        '<xf numFmtId="49" fontId="0" fillId="3" borderId="0" xfId="0" applyNumberFormat="1" applyFill="1"/>'
        '<xf numFmtId="164" fontId="0" fillId="3" borderId="0" xfId="0" applyNumberFormat="1" applyFill="1"/>'
        '<xf numFmtId="49" fontId="2" fillId="0" borderId="0" xfId="0" applyNumberFormat="1" applyFont="1"/>'
        '<xf numFmtId="49" fontId="2" fillId="3" borderId="0" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1"/>'
        '</cellXfs>'
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
        '</styleSheet>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '</Types>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Tài khoản" sheetId="1" r:id="rId1"/></sheets>'
        '</workbook>'
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '</Relationships>'
    )

    with NamedTemporaryFile(dir=destination.parent, suffix=".xlsx", delete=False) as stream:
        temp = Path(stream.name)
    try:
        with ZipFile(temp, "w") as archive:
            archive.writestr("[Content_Types].xml", content_types.encode("utf-8"))
            archive.writestr("_rels/.rels", root_rels.encode("utf-8"))
            archive.writestr("xl/workbook.xml", workbook_xml.encode("utf-8"))
            archive.writestr("xl/_rels/workbook.xml.rels", wb_rels.encode("utf-8"))
            archive.writestr("xl/styles.xml", styles_xml.encode("utf-8"))
            archive.writestr("xl/worksheets/sheet1.xml", sheet_xml.encode("utf-8"))
        temp.replace(destination)
    finally:
        temp.unlink(missing_ok=True)


def export_workbook(path, rows, include_passwords):
    passwords = {}
    if include_passwords:
        wanted = {r["key"] for r in rows if r["imported"]}
        with closing(history_db()) as db:
            passwords = {key: secret for key, secret in db.execute("SELECT task,secret FROM excel_accounts")
                         if key in wanted}
        if len(passwords) != len(wanted):
            raise WorkbookError("Danh sách đã thay đổi. Hãy xuất lại.")
    headings = ["Tài khoản", "Mật khẩu" if include_passwords else "Mật khẩu (ẩn)",
                "Máy (ADB)", "Đã chơi", "Mục tiêu", "Còn lại", "Trạng thái", "Cập nhật", "Nguồn"]
    export_rows = []
    for row in rows:
        done = row["status"] == "done"
        target = row["target"] or (0 if done else None)
        values = (row["name"], passwords.get(row["key"]), row["device"], row["games"], target,
                  max(0, target-row["games"]) if target is not None else None,
                  "Hoàn tất" if done else row["status"], datetime.fromtimestamp(row["updated"]),
                  "Excel" if row["imported"] else "Tool")
        export_rows.append((values, done))
    _write_xlsx_stdlib(Path(path), headings, export_rows)
    return len(rows)
