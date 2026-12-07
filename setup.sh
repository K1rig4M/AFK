#!/bin/bash
echo "Создаю файлы проекта..."

# ─── 1. requirements.txt ───
cat > requirements.txt << 'REQ'
PySide6>=6.5
opencv-python>=4.8
numpy>=1.24
REQ

# ─── 2. config.py ───
cat > config.py << 'PY'
import os
import sys

IS_WINDOWS = sys.platform.startswith("win")
IS_LINUX   = sys.platform.startswith("linux")

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
    BUNDLE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    BUNDLE_DIR = BASE_DIR

if IS_WINDOWS:
    BS_DIR      = r"C:\Program Files\BlueStacks_nxt"
    ADB_PATH    = os.path.join(BS_DIR, "adb.exe")
    PLAYER_PATH = os.path.join(BS_DIR, "HD-Player.exe")
else:
    BS_DIR      = ""
    ADB_PATH    = "adb"
    PLAYER_PATH = ""

GAME_PACKAGE  = "com.wargaming.tanksblitz"
ACCOUNTS_FILE = os.path.join(BASE_DIR, "accounts.json")
TEMPLATES_DIR = os.path.join(BUNDLE_DIR, "assets", "templates")

FARM_LOOP_DELAY = 3
MAX_BATTLE_TIME = 420
MATCH_THRESHOLD = 0.75
PY

# ─── 3. accounts.py ───
cat > accounts.py << 'PY'
import json
import os
from config import ACCOUNTS_FILE

def load_accounts():
    if not os.path.exists(ACCOUNTS_FILE):
        return []
    with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []

def save_accounts(accounts):
    with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
        json.dump(accounts, f, ensure_ascii=False, indent=2)

def add_account(name: str, port: int):
    accounts = load_accounts()
    if any(a["port"] == port for a in accounts):
        return False, "Порт уже используется"
    accounts.append({"name": name, "port": port, "enabled": True, "last_run": None, "battles": 0})
    save_accounts(accounts)
    return True, "OK"

def remove_account(port: int):
    accounts = [a for a in load_accounts() if a["port"] != port]
    save_accounts(accounts)

def update_account(port: int, **kwargs):
    accounts = load_accounts()
    for a in accounts:
        if a["port"] == port: a.update(kwargs)
    save_accounts(accounts)
PY

# ─── 4. bluestacks.py ───
cat > bluestacks.py << 'PY'
import subprocess
from config import ADB_PATH, GAME_PACKAGE

def adb(port: int, *args, timeout=15):
    cmd = [ADB_PATH, "-s", f"127.0.0.1:{port}"] + list(args)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, r.stdout + r.stderr
    except subprocess.TimeoutExpired: return False, "ADB timeout"
    except FileNotFoundError: return False, f"ADB не найден: {ADB_PATH}"

def check_instance(port: int):
    ok, out = adb(port, "get-state")
    return ok and "device" in out

def launch_game(port: int):
    return adb(port, "shell", "monkey", "-p", GAME_PACKAGE, "-c", "android.intent.category.LAUNCHER", "1")

def is_game_running(port: int):
    ok, out = adb(port, "shell", "pidof", GAME_PACKAGE)
    return ok and out.strip().isdigit()

def tap(port: int, x: int, y: int):
    return adb(port, "shell", "input", "tap", str(x), str(y))

def swipe(port: int, x1, y1, x2, y2, duration=300):
    return adb(port, "shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(duration))

def screenshot(port: int, local_path: str):
    try:
        cmd = [ADB_PATH, "-s", f"127.0.0.1:{port}", "exec-out", "screencap", "-p"]
        with open(local_path, "wb") as f:
            subprocess.run(cmd, stdout=f, stderr=subprocess.PIPE, timeout=15)
        return True
    except: return False
PY

# ─── 5. farming.py ───
cat > farming.py << 'PY'
import os
import time
import cv2
from config import TEMPLATES_DIR, FARM_LOOP_DELAY, MAX_BATTLE_TIME, MATCH_THRESHOLD
import bluestacks

_templates = {}
def load_template(name):
    if name in _templates: return _templates[name]
    path = os.path.join(TEMPLATES_DIR, name)
    if not os.path.exists(path): return None
    tpl = cv2.imread(path, cv2.IMREAD_COLOR)
    _templates[name] = tpl
    return tpl

def find_on_screen(screen, name, threshold=MATCH_THRESHOLD):
    tpl = load_template(name)
    if tpl is None: return None
    res = cv2.matchTemplate(screen, tpl, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(res)
    if max_val < threshold: return None
    h, w = tpl.shape[:2]
    return (max_loc[0] + w // 2, max_loc[1] + h // 2, max_val)

def grab_screen(port, tmp_path="/tmp/_screen.png"):
    if not bluestacks.screenshot(port, tmp_path): return None
    return cv2.imread(tmp_path, cv2.IMREAD_COLOR)

def click_template(port, name, threshold=MATCH_THRESHOLD):
    screen = grab_screen(port)
    if screen is None: return False
    hit = find_on_screen(screen, name, threshold)
    if not hit: return False
    bluestacks.tap(port, hit[0], hit[1])
    return True

def wait_for_template(port, name, timeout=30, interval=1.0, threshold=MATCH_THRESHOLD):
    t0 = time.time()
    while time.time() - t0 < timeout:
        screen = grab_screen(port)
        if screen is not None:
            hit = find_on_screen(screen, name, threshold)
            if hit: return hit
        time.sleep(interval)
    return None

def farm_account(port, log=print, stop_check=lambda: False):
    log(f"[{port}] Запуск игры...")
    if not bluestacks.is_game_running(port):
        bluestacks.launch_game(port)
        time.sleep(20)
    battles = 0
    while not stop_check():
        hit = wait_for_template(port, "battle_btn.png", timeout=60)
        if not hit:
            time.sleep(FARM_LOOP_DELAY)
            continue
        bluestacks.tap(port, hit[0], hit[1])
        t0 = time.time()
        while time.time() - t0 < MAX_BATTLE_TIME:
            if stop_check(): return battles
            if click_template(port, "return_btn.png"):
                battles += 1
                log(f"[{port}] Бой #{battles} завершён")
                break
            time.sleep(2)
        time.sleep(FARM_LOOP_DELAY)
    return battles
PY

# ─── 6. gui.py ───
cat > gui.py << 'PY'
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QPushButton, QListWidget, QLineEdit, QSpinBox, QDialog, QDialogButtonBox,
    QFormLayout, QMessageBox, QCheckBox, QTableWidget, QTableWidgetItem, QHeaderView, QTextEdit)
from PySide6.QtCore import Qt, QTimer, QThread, Signal
from accounts import load_accounts, add_account, remove_account, update_account
import bluestacks, farming, config

class AddAccountDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent); self.setWindowTitle("Добавить аккаунт"); self.setMinimumWidth(340)
        self.name_edit = QLineEdit(); self.name_edit.setPlaceholderText("main_acc")
        self.port_spin = QSpinBox(); self.port_spin.setRange(5555, 65535); self.port_spin.setValue(5555)
        form = QFormLayout(); form.addRow("Имя:", self.name_edit); form.addRow("Порт:", self.port_spin)
        b = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        b.accepted.connect(self.accept); b.rejected.connect(self.reject)
        l = QVBoxLayout(self); l.addLayout(form); l.addWidget(QLabel("<i>Порт в BS → Настройки → Дополнительно</i>")); l.addWidget(b)
    def get_data(self): return self.name_edit.text().strip(), self.port_spin.value()

class FarmWorker(QThread):
    log_signal = Signal(str); finished_signal = Signal()
    def __init__(self, accounts): super().__init__(); self.accounts = accounts; self._stop = False
    def stop(self): self._stop = True
    def _log(self, m): self.log_signal.emit(m)
    def _stop_check(self): return self._stop
    def run(self):
        for acc in self.accounts:
            if self._stop: break
            port = acc["port"]; self._log(f"─── {acc['name']} (порт {port}) ───")
            if not bluestacks.check_instance(port): self._log(f"[{port}] ❌ оффлайн, пропуск"); continue
            try:
                n = farming.farm_account(port, log=self._log, stop_check=self._stop_check)
                update_account(port, battles=acc.get("battles", 0) + n)
                self._log(f"[{port}] ✅ боёв: {n}")
            except Exception as e: self._log(f"[{port}] 💥 {e}")
        self.finished_signal.emit()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("Tanks of Peace — Auto Farm"); self.resize(980, 650)
        self.accounts = load_accounts(); self.worker = None
        tabs = QTabWidget(); tabs.addTab(self.tab_today(), "Сегодня"); tabs.addTab(self.tab_queue(), "Очередь")
        tabs.addTab(self.tab_autostart(), "Авто-запуск"); tabs.addTab(self.tab_settings(), "Настройки")
        self.setCentralWidget(tabs)
        self.timer = QTimer(self); self.timer.timeout.connect(self.refresh_statuses); self.timer.start(3000)

    def tab_today(self):
        w = QWidget(); v = QVBoxLayout(w)
        self.accounts_table = QTableWidget(); self.accounts_table.setColumnCount(5)
        self.accounts_table.setHorizontalHeaderLabels(["Аккаунт", "Порт", "Статус", "Игра", "Боёв"])
        self.accounts_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); v.addWidget(self.accounts_table)
        row = QHBoxLayout(); add_btn = QPushButton("➕"); rem_btn = QPushButton("🗑"); start_btn = QPushButton("▶ Старт"); stop_btn = QPushButton("⏹ Стоп")
        add_btn.clicked.connect(self.on_add); rem_btn.clicked.connect(self.on_remove)
        start_btn.clicked.connect(self.on_start); stop_btn.clicked.connect(self.on_stop)
        row.addWidget(add_btn); row.addWidget(rem_btn); row.addStretch(); row.addWidget(start_btn); row.addWidget(stop_btn); v.addLayout(row)
        self.log_view = QTextEdit(); self.log_view.setReadOnly(True); self.log_view.setMaximumHeight(180)
        v.addWidget(QLabel("Лог:")); v.addWidget(self.log_view); self.fill_table(); return w

    def tab_queue(self):
        w = QWidget(); v = QVBoxLayout(w); v.addWidget(QLabel("Очередь:")); self.queue_list = QListWidget(); v.addWidget(self.queue_list)
        b = QPushButton("Обновить"); b.clicked.connect(self.refresh_queue); v.addWidget(b); self.refresh_queue(); return w

    def tab_autostart(self):
        w = QWidget(); v = QVBoxLayout(w); self.autostart_check = QCheckBox("Автозапуск"); self.farm_hours = QSpinBox(); self.farm_hours.setRange(1, 24); self.farm_hours.setValue(8)
        r = QHBoxLayout(); r.addWidget(QLabel("Часов:")); r.addWidget(self.farm_hours); r.addStretch(); v.addWidget(self.autostart_check); v.addLayout(r); v.addStretch(); return w

    def tab_settings(self):
        w = QWidget(); v = QVBoxLayout(w); self.adb_edit = QLineEdit(config.ADB_PATH); self.bs_edit = QLineEdit(config.PLAYER_PATH)
        v.addWidget(QLabel("adb.exe:")); v.addWidget(self.adb_edit); v.addWidget(QLabel("HD-Player.exe:")); v.addWidget(self.bs_edit)
        b = QPushButton("Проверить ADB"); b.clicked.connect(self.test_adb); v.addWidget(b); v.addStretch(); return w

    def fill_table(self):
        self.accounts = load_accounts(); self.accounts_table.setRowCount(len(self.accounts))
        for i, a in enumerate(self.accounts):
            self.accounts_table.setItem(i, 0, QTableWidgetItem(a["name"])); self.accounts_table.setItem(i, 1, QTableWidgetItem(str(a["port"])))
            self.accounts_table.setItem(i, 2, QTableWidgetItem("—")); self.accounts_table.setItem(i, 3, QTableWidgetItem("—")); self.accounts_table.setItem(i, 4, QTableWidgetItem(str(a.get("battles", 0))))

    def refresh_statuses(self):
        for i, a in enumerate(self.accounts):
            port = a["port"]; online = bluestacks.check_instance(port); game = bluestacks.is_game_running(port) if online else False
            self.accounts_table.setItem(i, 2, QTableWidgetItem("🟢" if online else "🔴")); self.accounts_table.setItem(i, 3, QTableWidgetItem("🎮" if game else "—"))

    def refresh_queue(self):
        self.queue_list.clear()
        for a in load_accounts(): self.queue_list.addItem(f'{a["name"]} (порт {a["port"]})')

    def on_add(self):
        d = AddAccountDialog(self)
        if d.exec():
            name, port = d.get_data()
            if not name: QMessageBox.warning(self, "Ошибка", "Введи имя"); return
            ok, msg = add_account(name, port)
            if ok: self.fill_table(); self.refresh_queue()
            else: QMessageBox.warning(self, "Ошибка", msg)

    def on_remove(self):
        r = self.accounts_table.currentRow()
        if r < 0: return
        remove_account(int(self.accounts_table.item(r, 1).text())); self.fill_table(); self.refresh_queue()

    def on_start(self):
        if not self.accounts: QMessageBox.warning(self, "Пусто", "Добавь аккаунт"); return
        if self.worker and self.worker.isRunning(): return
        self.log_view.clear(); self.worker = FarmWorker(load_accounts())
        self.worker.log_signal.connect(self.append_log); self.worker.finished_signal.connect(lambda: self.append_log("=== Фарм завершён ==="))
        self.worker.start()

    def on_stop(self):
        if self.worker: self.worker.stop(); self.append_log("⏹ Остановка...")

    def append_log(self, m): self.log_view.append(m)

    def test_adb(self):
        if not self.accounts: QMessageBox.warning(self, "Нет аккаунтов", "Добавь аккаунт"); return
        ok, out = bluestacks.adb(self.accounts[0]["port"], "get-state")
        QMessageBox.information(self, "ADB тест", ("✅\n\n" if ok else "❌\n\n") + out)

def run():
    app = QApplication([]); w = MainWindow(); w.show(); app.exec()
PY

# ─── 7. main.py ───
cat > main.py << 'PY'
from gui import run
if __name__ == "__main__":
    run()
PY

# ─── 8. .github/workflows/build.yml ───
mkdir -p .github/workflows
cat > .github/workflows/build.yml << 'YAML'
name: Build Windows EXE
on:
  push:
    branches: [ main ]
  workflow_dispatch:
jobs:
  build:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install deps
        run: |
          python -m pip install --upgrade pip
          pip install PySide6 opencv-python numpy pyinstaller
      - name: Build
        run: |
          pyinstaller --onefile --windowed --name TanksFarm --add-data "assets;assets" main.py
      - name: Upload artifact
        uses: actions/upload-artifact@v4
        with:
          name: TanksFarm-Windows
          path: dist/TanksFarm.exe
YAML

echo "✅ Готово! Все файлы созданы."
