"""FIFO work allocation for display names. No passwords or login tokens."""
import hashlib
import json
import os
import re
import sqlite3
import threading
import time
import unicodedata
import uuid
from collections import deque
from contextlib import closing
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


def roster_id(names):
    # Sharing a queue depends on the ordered names, never on a machine's match limit.
    return plan(names, None)["signature"]


def account_label(value):
    value = unicodedata.normalize("NFC", value.strip())
    if not value or value.startswith("#") or parse_names(value) != [value]:
        raise ValueError("Nhập một tên tài khoản viết liền, không kèm mật khẩu.")
    return value


def history_db():
    root = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "TFTAutoBot"
    root.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(root / "runs.sqlite3")
    db.execute("""CREATE TABLE IF NOT EXISTS runs (
        task TEXT PRIMARY KEY, name TEXT, device TEXT, target INTEGER,
        games INTEGER, updated INTEGER, status TEXT)""")
    return db


def start_run(name, device):
    with closing(history_db()) as db, db:
        row = db.execute("""SELECT task,target FROM runs WHERE name=? AND device=?
            AND status!='done' ORDER BY updated DESC, rowid DESC LIMIT 1""", (name, device)).fetchone()
        key = row[0] if row else uuid.uuid4().hex
        db.execute("""INSERT INTO runs VALUES (?,?,?,?,0,?, 'Đang chạy')
            ON CONFLICT(task) DO UPDATE SET status='Đang chạy', updated=excluded.updated""",
            (key, name, device, 0, int(time.time())))
        return key, row[1] if row else 0


def start_generated_runs(numbers, limits):
    """Allocate a fresh name and progress key per device in one transaction."""
    runs = {}
    with closing(history_db()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        for device, number in numbers.items():
            while True:
                key = uuid.uuid4().hex
                name = f"May{number:02d}-{key[:10]}"
                if not db.execute("SELECT 1 FROM runs WHERE name=? COLLATE NOCASE LIMIT 1",
                                  (name,)).fetchone():
                    break
            db.execute("""INSERT INTO runs (task,name,device,target,games,updated,status)
                          VALUES (?,?,?,?,0,?, 'Đang chạy')""",
                       (key, name, device, limits.get(device, 0), int(time.time())))
            runs[device] = (key, name)
    return runs


def update_run(key, games, status, target=None):
    with closing(history_db()) as db, db:
        db.execute("UPDATE runs SET status=?, games=?, updated=?, target=COALESCE(?,target) WHERE task=?",
                   (status, games, int(time.time()), target, key))


def history(active):
    with closing(history_db()) as db:
        db.row_factory = sqlite3.Row
        rows = [dict(row) for row in db.execute("SELECT rowid AS id, * FROM runs ORDER BY updated DESC, rowid DESC")]
    for row in rows:
        row["active"] = row.pop("task") in active
        if not row["active"] and row["status"] in ("Đang chạy", "Đang đăng xuất"):
            row["status"] = "Đã dừng"
    return rows


class Roster:
    """One claim per device. Retain unfinished assignments when restarting."""
    def __init__(self, names, limit, devices, root=None, *, selected=None):
        self.lock = threading.Lock()
        self.names = names
        self.devices = devices
        if root is None:
            root = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "TFTAutoBot" / "lists"
        root.mkdir(parents=True, exist_ok=True)
        self.path = root / (roster_id(names) + ".json")
        # Import the previous per-limit file once, keeping the old file intact.
        source = self.path if self.path.exists() else root / (plan(names, limit)["signature"] + ".json")
        self.data = {"cycle": uuid.uuid4().hex, "done": [], "owners": {}, "logout": []}
        if source.exists():
            saved = json.loads(source.read_text(encoding="utf8"))
            if len(saved["done"]) < len(names):
                self.data = saved
        self.owners = self.data["owners"]
        # Keep the same devices on resume. Don't sign out an unrelated device.
        missing = set(self.owners) - set(devices)
        if missing and selected is None:
            raise ValueError("Cần kết nối lại máy đang giữ lượt: " + ", ".join(sorted(missing)))
        claimed = set(self.owners.values()) | set(self.data["done"])
        self.pending = deque(i for i in range(len(names)) if i not in claimed)
        self.claim(devices if selected is None else selected)

    def claim(self, devices):
        """Join an existing run without taking an idle machine's saved turn."""
        with self.lock:
            for device in devices:
                if device not in self.owners and self.pending:
                    self.owners[device] = self.pending.popleft()
            self._save()
            return [d for d in devices if d in self.owners]

    def _save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data), encoding="utf8")
        tmp.replace(self.path)

    def current(self, device):
        with self.lock:
            if device not in self.owners:
                return None
            i = self.owners[device]
            return dict(name=self.names[i],
                        number=i+1, total=len(self.names),
                        completed=len(self.data["done"]), logout=i in self.data["logout"],
                        progress=digest(f"{self.data['cycle']}:{i}"))

    def played(self, device):
        with self.lock:
            i = self.owners[device]
            if i not in self.data["logout"]:
                self.data["logout"].append(i)
                self._save()

    def finish(self, device, *, claim_next=True):
        with self.lock:
            i = self.owners[device]
            if i not in self.data["logout"]:
                raise RuntimeError("Tài khoản chưa đủ số trận.")
            self.data["logout"].remove(i)
            self.data["done"].append(i)
            del self.owners[device]
            if claim_next and self.pending:
                self.owners[device] = self.pending.popleft()
            self._save()
            return len(self.data["done"])
