"""FIFO work allocation for display names. No passwords or login tokens."""
import hashlib
import json
import os
import re
import threading
import unicodedata
import uuid
from collections import deque
from pathlib import Path


def scan_accounts(path):
    """Import labels only. Ignore everything after the first space or tab."""
    lines = []
    readonly = False
    try:
        source = path.open("rb")
    except FileNotFoundError:
        return {"text": "", "count": 0, "readonly": False}
    with source:
        for line_no, raw in enumerate(source, 1):
            row = raw.removeprefix(b"\xef\xbb\xbf").strip(b" \r\n")
            # Keep normal comment lines editable, even when they contain spaces.
            sep = re.search(rb"\t" if row.startswith(b"#") else rb"[ \t]", row)
            first = row[:sep.start()] if sep else row
            try:
                label = first.decode("utf-8")
            except UnicodeDecodeError:
                raise ValueError(f"acc.txt dòng {line_no} cần được lưu dạng UTF-8.") from None
            if sep:
                readonly = True
                if not label.strip():
                    raise ValueError(f"acc.txt dòng {line_no} thiếu tên ở cột đầu.")
            lines.append(label)
    text = "\n".join(lines)
    names = parse_names(text)
    return {"text": "\n".join(names) if readonly else text,
            "count": len(names), "readonly": readonly}


def parse_names(text):
    names, seen = [], {}
    for line_no, raw in enumerate(text.lstrip("\ufeff").splitlines(), 1):
        name = unicodedata.normalize("NFC", raw.strip())
        if not name or name.startswith("#"):
            continue
        if (len(name) > 64 or not name.isprintable() or
                any(c.isspace() or c in "|:;," for c in name)):
            raise ValueError(f"acc.txt dòng {line_no}: chỉ nhập một tên viết liền, không nhập mật khẩu.")
        key = name.casefold()
        if key in seen:
            raise ValueError(f"acc.txt có tên trùng ở dòng {seen[key]} và {line_no}.")
        seen[key] = line_no
        names.append(name)
    return names


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def plan(names, limit):
    # The confirmation dialog is bound to this exact list in this order.
    signature = digest(json.dumps([limit, [n.casefold() for n in names]]))
    return {"count": len(names), "signature": signature}


class Roster:
    """One claim per device. Retain unfinished assignments when restarting."""
    def __init__(self, names, limit, devices, root=None):
        self.lock = threading.Lock()
        self.names = names
        self.limit = limit
        self.devices = devices
        if root is None:
            root = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "TFTAutoBot" / "lists"
        root.mkdir(parents=True, exist_ok=True)
        self.path = root / (plan(names, limit)["signature"] + ".json")
        self.data = {"cycle": uuid.uuid4().hex, "done": [], "owners": {}, "logout": []}
        if self.path.exists():
            saved = json.loads(self.path.read_text(encoding="utf8"))
            if len(saved["done"]) < len(names):
                self.data = saved
        self.owners = self.data["owners"]
        # Keep the same devices on resume. Don't sign out an unrelated device.
        missing = set(self.owners) - set(devices)
        if missing:
            raise ValueError("Cần kết nối lại máy đang giữ lượt: " + ", ".join(sorted(missing)))
        claimed = set(self.owners.values()) | set(self.data["done"])
        self.pending = deque(i for i in range(len(names)) if i not in claimed)
        for device in devices:
            if device not in self.owners and self.pending:
                self.owners[device] = self.pending.popleft()
        self._save()

    def _save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data), encoding="utf8")
        tmp.replace(self.path)

    def current(self, device):
        with self.lock:
            if device not in self.owners:
                return None
            i = self.owners[device]
            return dict(name=self.names[i], number=i+1, total=len(self.names),
                        completed=len(self.data["done"]), logout=i in self.data["logout"],
                        progress=digest(f"{self.data['cycle']}:{i}"))

    def played(self, device):
        with self.lock:
            i = self.owners[device]
            if i not in self.data["logout"]:
                self.data["logout"].append(i)
                self._save()

    def finish(self, device):
        with self.lock:
            i = self.owners[device]
            if i not in self.data["logout"]:
                raise RuntimeError("Tài khoản chưa đủ số trận.")
            self.data["logout"].remove(i)
            self.data["done"].append(i)
            del self.owners[device]
            if self.pending:
                self.owners[device] = self.pending.popleft()
            self._save()
            return len(self.data["done"])
