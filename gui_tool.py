"""Offline Qt WebEngine host for the React dashboard. All ADB work stays in Python."""
import importlib
import json
import os
from pathlib import Path
import sys
import threading
import time

from PySide6.QtCore import QObject, Qt, QUrl, Signal, Slot
from PySide6.QtGui import QColor
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
import tool
from account_flow import Handoff
from roster import Roster, parse_names, plan, scan_accounts

HERE = Path(__file__).resolve().parent
ENTRY = HERE / "web" / "dist" / "index.html"


class Bridge(QObject):
    update = Signal(str)
    received = Signal(object)

    def __init__(self, parent):
        super().__init__(parent)
        self.devices = []
        self.running = set()
        self.scanning = False
        self.dirty = False
        self.account_file = HERE / "acc.txt"
        self.gates = {}
        self.roster = None
        self.received.connect(self.deliver, Qt.QueuedConnection)

    @Slot(object)
    def deliver(self, event):
        if event["kind"] == "devices":
            self.scanning = False
            self.devices = list(dict.fromkeys(event["devices"]))
            event["devices"] = self.devices
        elif event["kind"] == "phase":
            wake = event.pop("wake", None)
            self.gates.pop(event["device"], None)
            if wake is not None:
                self.gates[event["device"]] = (event["gate"], wake)
        elif event["kind"] == "end":
            self.gates.pop(event["device"], None)
            self.running.discard(event["device"])
        self.update.emit(json.dumps(event, ensure_ascii=False))

    def scan(self, adb, ports):
        try:
            tool.set_adb_path(adb)
            devices = tool.get_active_devices(custom_ports=ports or None)
            event = dict(kind="devices", devices=devices)
        except Exception as exc:
            event = dict(kind="devices", devices=[], error=str(exc))
        self.received.emit(event)

    def worker(self, device, index, config):
        def log(text):
            self.received.emit(dict(kind="log", device=device, time=time.strftime("%H:%M:%S"),
                                    text=text.removeprefix(f"[TAB {index} - {device}] "), games=bot.sotran))
        try:
            status = "Đã dừng"
            if not self.roster:
                bot = tool.AutoBot(device, index, log_callback=log, config=config)
                if not tool.STOP_BOT:
                    bot.chay_tu_choi()
                if bot.sotran >= bot.gioi_han_tran:
                    status = "done"
            while self.roster and not tool.STOP_BOT:
                job = self.roster.current(device)
                if not job:
                    status = "done"
                    break
                bot = tool.AutoBot(device, index, log_callback=log,
                                   config={**config, "progress_key": job["progress"]})
                flow = Handoff(bot, self.received.emit)
                bot._restore()
                self.received.emit(dict(kind="account", device=device, name=job["name"],
                                        number=job["number"], total=job["total"], games=bot.sotran))
                bot.log(f"Nhận tài khoản {job['number']}/{job['total']} từ acc.txt.")
                resume_logout = job["logout"] or bot.sotran >= bot.gioi_han_tran
                if not resume_logout:
                    if not flow.login() or tool.STOP_BOT:
                        break
                    flow.phase("Đang chạy")
                    bot.chay_tu_choi()
                    if bot.sotran < bot.gioi_han_tran:
                        break
                self.roster.played(device)
                if tool.STOP_BOT or not flow.logout(resume_logout) or tool.STOP_BOT:
                    break
                completed = self.roster.finish(device)
                bot.log(f"done · Đã đăng xuất. Hoàn tất {completed}/{job['total']} tài khoản.")
                self.received.emit(dict(kind="completed", device=device, completed=completed,
                                        total=job["total"]))
        except Exception as exc:
            self.received.emit(dict(kind="log", device=device, time=time.strftime("%H:%M:%S"),
                                    text=f"Lỗi: {exc}"))
            status = "Lỗi"
        self.received.emit(dict(kind="end", device=device, status=status))

    def stop(self):
        tool.STOP_BOT = True
        tool.PAUSE_BOT = False
        self.gates.clear()

    def account_text(self):
        return scan_accounts(self.account_file)["text"]

    @Slot(str, result=str)
    def request(self, raw):
        try:
            payload = json.loads(raw)
            return json.dumps({"value": self.dispatch(payload)}, ensure_ascii=False)
        except Exception as exc:
            return json.dumps({"error": str(exc)}, ensure_ascii=False)

    def dispatch(self, data):
        op = data["op"]
        if op == "ready":
            return {"adb": tool.ADB, "limit": tool.GIOI_HAN_TRAN}
        if op == "copy":
            QApplication.clipboard().setText(data["text"])
            return
        if op == "read":
            return self.account_text()
        if op == "scan_accounts":
            return scan_accounts(self.account_file)
        if op == "plan":
            if self.dirty:
                raise ValueError("Hãy lưu acc.txt trước khi bắt đầu.")
            return plan(parse_names(self.account_text()), int(data["limit"]))
        if op == "dirty":
            self.dirty = bool(data["value"])
            return
        if op == "save":
            if self.running:
                raise ValueError("Dừng bot trước khi sửa danh sách.")
            if scan_accounts(self.account_file)["readonly"]:
                raise ValueError("acc.txt có nhiều cột. Hãy sửa trong tệp rồi bấm Quét lại.")
            names = parse_names(data["text"])
            tmp = self.account_file.with_suffix(".txt.tmp")
            tmp.write_text(data["text"], encoding="utf8")
            tmp.replace(self.account_file)
            self.dirty = False
            return len(names)
        if op == "ack":
            device = data["device"]
            gate = self.gates.get(device)
            if not gate or gate[0] != data["gate"] or tool.PAUSE_BOT or tool.STOP_BOT:
                raise ValueError("Lượt chờ đã thay đổi hoặc đang tạm dừng.")
            self.gates.pop(device)
            gate[1].set()
            return
        if op == "stop" and self.running:
            self.stop()
            return
        if op == "pause" and self.running and not tool.STOP_BOT:
            tool.PAUSE_BOT = not tool.PAUSE_BOT
            return tool.PAUSE_BOT
        if self.running or self.scanning:
            raise ValueError("Hãy chờ tác vụ hiện tại hoàn tất.")
        if op == "browse":
            return QFileDialog.getOpenFileName(self.parent(), "Chọn ADB", "", "ADB (adb.exe)")[0]
        if op == "scan":
            ports = [p.strip() for p in data["ports"].split(",") if p.strip()]
            if any(not p.isdecimal() or not 1 <= int(p) <= 65535 for p in ports):
                raise ValueError("Cổng MuMu phải nằm trong khoảng 1–65535.")
            adb = data["adb"].strip() or tool.find_adb_path()
            if Path(adb).name.lower() not in ("adb", "adb.exe", "adb_server.exe"):
                raise ValueError("Hãy chọn đúng tệp adb.exe.")
            self.scanning = True
            threading.Thread(target=self.scan, args=(adb, ports), daemon=True).start()
            return
        if op == "start" and self.devices and data.get("confirmed") is True:
            if self.devices != data["devices"]:
                raise ValueError("Danh sách máy đã thay đổi. Hãy quét lại.")
            cfg = data["config"]
            try:
                config = {k: int(cfg[k]) for k in ("gioi_han_tran", "x_thoat", "y_thoat")}
                config["confirm_account"] = cfg.get("confirm_account") is True
                for key in ("threshold_normal", "threshold_thoat"):
                    config[key] = float(cfg[key])
                    if not .1 <= config[key] <= 1:
                        raise ValueError
                if config["gioi_han_tran"] < 1:
                    raise ValueError
            except (TypeError, ValueError, KeyError):
                raise ValueError("Kiểm tra lại số trận, tọa độ và ngưỡng nhận diện.") from None
            names = parse_names(self.account_text())
            limit = config["gioi_han_tran"]
            if self.dirty or data.get("signature") != plan(names, limit)["signature"]:
                raise ValueError("acc.txt đã thay đổi. Kiểm tra danh sách và xác nhận lại.")
            self.roster = Roster(names, limit, self.devices) if names else None
            adb = tool.ADB
            importlib.reload(tool)
            tool.set_adb_path(adb)
            assigned = list(self.roster.owners) if self.roster else self.devices
            self.running = set(assigned)
            self.deliver(dict(kind="start", devices=self.devices, assigned=assigned, limit=limit,
                              total=len(names), completed=len(self.roster.data["done"]) if names else 0))
            for i, d in enumerate(self.devices, 1):
                if d in assigned:
                    threading.Thread(target=self.worker, args=(d, i, config), daemon=True).start()
            return
        raise ValueError("Không thể thực hiện thao tác này.")


class LocalPage(QWebEnginePage):
    def acceptNavigationRequest(self, url, kind, main_frame):
        return main_frame and url == QUrl.fromLocalFile(str(ENTRY))

    def javaScriptConsoleMessage(self, level, message, line, source):
        if sys.stderr and level == QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel:
            print(f"UI {line}: {message}", file=sys.stderr)


class App(QWebEngineView):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TFT Auto Bot")
        self.setMinimumSize(760, 540)
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1200, screen.width()-40), min(780, screen.height()-60))
        self.setContextMenuPolicy(Qt.NoContextMenu)
        self.setAcceptDrops(False)
        self.setPage(LocalPage(self))
        self.page().setBackgroundColor(QColor("#102935"))
        self.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls, False)
        self.settings().setAttribute(QWebEngineSettings.JavascriptCanOpenWindows, False)
        self.settings().setAttribute(QWebEngineSettings.WebGLEnabled, True)
        self.channel = QWebChannel(self)
        self.bridge = Bridge(self)
        self.channel.registerObject("bot", self.bridge)
        self.page().setWebChannel(self.channel)
        self.load(QUrl.fromLocalFile(str(ENTRY)))

    def closeEvent(self, event):
        messages = []
        if self.bridge.running:
            messages.append("Dừng tất cả máy đang chạy?")
        if self.bridge.dirty:
            messages.append("Bỏ thay đổi tài khoản chưa lưu?")
        if messages and QMessageBox.question(self, "Đóng TFT Auto Bot", "\n".join(messages),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            event.ignore()
            return
        if self.bridge.running:
            self.bridge.stop()
        event.accept()


def main():
    os.chdir(HERE)
    app = QApplication(sys.argv)
    if not ENTRY.is_file():
        QMessageBox.critical(None, "TFT Auto Bot", "Thiếu web/dist. Chạy npm ci và npm run build trong thư mục web.")
        return 1
    window = App()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
