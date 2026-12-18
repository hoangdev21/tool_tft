"""Excel import and filtered exports for the local account manager."""
from contextlib import closing
from datetime import datetime
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from zipfile import ZipFile

from roster import history_db, import_accounts


class WorkbookError(ValueError):
    """Validation failure safe to display without including a cell value."""


def _excel():
    try:
        import openpyxl
    except ImportError:
        raise WorkbookError(r"Thiếu openpyxl. Chạy .\.venv\Scripts\python.exe -m pip install openpyxl") from None
    return openpyxl


def _text(cell):
    value = cell.value
    if value is None:
        return ""
    if cell.data_type in ("e", "f"):
        raise WorkbookError("Có lỗi hoặc công thức. Hãy lưu giá trị dưới dạng Text.")
    if isinstance(value, str):
        return value
    if type(value) is int and 0 <= value < 10**15:
        fmt = cell.number_format
        if fmt == "General" or fmt == "@":
            return str(value)
        if re.fullmatch("0+", fmt):
            return str(value).zfill(len(fmt))
    raise WorkbookError("Định dạng có thể làm sai dữ liệu. Hãy lưu ô dưới dạng Text.")


def _read_sheet(sheet):
    first = True
    sheet.reset_dimensions()
    for i, (a, b) in enumerate(sheet.iter_rows(max_col=2), 1):
        try:
            name, password = _text(a), _text(b)
            if not name and not password:
                continue
            if first:
                first = False
                if (name.strip().casefold() in {"tài khoản", "tên tài khoản", "tai khoan", "account", "username", "user", "login"}
                        and password.strip().casefold() in {"mật khẩu", "mat khau", "password", "pass", "mật khẩu (ẩn)"}):
                    continue
            if not name.strip():
                raise WorkbookError("Thiếu tài khoản ở cột A.")
            if name != name.strip() or not name.isprintable():
                raise WorkbookError("Kiểm tra khoảng trắng hoặc ký tự ẩn ở cột A.")
            if not password:
                raise WorkbookError("Thiếu mật khẩu ở cột B.")
            yield name, password
        except WorkbookError as exc:
            raise WorkbookError(f"{sheet.title}, dòng {i}. {exc}") from None


def import_workbook(path):
    excel = _excel()
    try:
        with ZipFile(path) as archive:
            if sum(entry.file_size for entry in archive.infolist()) > 128*1024*1024:
                raise WorkbookError("File quá lớn. Hãy chia thành các file nhỏ hơn.")
        with closing(excel.load_workbook(path, read_only=True, data_only=False, keep_links=False)) as book:
            records = [item for sheet in book.worksheets if sheet.sheet_state == "visible"
                       for item in _read_sheet(sheet)]
    except WorkbookError:
        raise
    except Exception:
        raise WorkbookError("Không mở được file. Hãy chọn file .xlsx hợp lệ, không khóa bằng mật khẩu.") from None
    if not records:
        raise WorkbookError("Không thấy dữ liệu ở hai cột A và B của các trang tính đang hiện.")
    return import_accounts(records)


def export_workbook(path, rows, include_passwords):
    excel = _excel()
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    passwords = {}
    if include_passwords:
        wanted = {r["key"] for r in rows if r["imported"]}
        with closing(history_db()) as db:
            passwords = {key: secret for key, secret in db.execute("SELECT task,secret FROM excel_accounts")
                         if key in wanted}
        if len(passwords) != len(wanted):
            raise WorkbookError("Danh sách đã thay đổi. Hãy xuất lại.")
    book = excel.Workbook()
    sheet = book.active
    sheet.title = "Tài khoản"
    sheet.freeze_panes = "B2"
    sheet.sheet_view.showGridLines = False
    headings = ["Tài khoản", "Mật khẩu" if include_passwords else "Mật khẩu (ẩn)",
                "Máy (ADB)", "Đã chơi", "Mục tiêu", "Còn lại", "Trạng thái", "Cập nhật", "Nguồn"]
    sheet.append(headings)
    for i, width in enumerate((28, 28, 24, 14, 14, 14, 24, 24, 16), 1):
        sheet.column_dimensions[get_column_letter(i)].width = width
    for cell in sheet[1]:
        cell.fill = PatternFill("solid", fgColor="15364B")
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(vertical="center")
    sheet.row_dimensions[1].height = 26
    for i, row in enumerate(rows, 2):
        done = row["status"] == "done"
        target = row["target"] or (0 if done else None)
        values = (row["name"], passwords.get(row["key"]), row["device"], row["games"], target,
                  max(0, target-row["games"]) if target is not None else None,
                  "Hoàn tất" if done else row["status"], datetime.fromtimestamp(row["updated"]),
                  "Excel" if row["imported"] else "Tool")
        for j, value in enumerate(values, 1):
            cell = sheet.cell(i, j, value)
            if isinstance(value, str):
                # Preserve leading zeros, literal '=' and other formula-like text.
                cell.data_type = "s"
                cell.number_format = "@"
            if j == 8:
                cell.number_format = "dd/mm/yyyy hh:mm:ss"
            if i % 2 == 0:
                cell.fill = PatternFill("solid", fgColor="EDF5FA")
            if j == 7 and done:
                cell.font = Font(color="00745D", bold=True)
    sheet.auto_filter.ref = sheet.dimensions
    destination = Path(path)
    with NamedTemporaryFile(dir=destination.parent, suffix=".xlsx", delete=False) as stream:
        temp = Path(stream.name)
    try:
        book.save(temp)
        temp.replace(destination)
    finally:
        book.close()
        temp.unlink(missing_ok=True)
    return len(rows)
