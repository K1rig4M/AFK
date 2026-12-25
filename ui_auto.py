"""Кнопка «Автоматизация» в главном окне. gui.py не меняется."""
import os
import re
import sys
import threading

import pytesseract
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (QDialog, QMainWindow, QMessageBox, QPlainTextEdit,
                               QPushButton, QToolBar, QVBoxLayout)

from core.bot import Stopped
from core.device import Device
from games.shadows.game import DEFAULTS, Game
from storage import JsonStorage

ADB = r"C:\Program Files\BlueStacks_nxt\HD-Adb.exe"
CONF = r"C:\ProgramData\BlueStacks_nxt\bluestacks.conf"


def setup_ocr():
    base = getattr(sys, "_MEIPASS", None)
    folder = os.path.join(base, "tesseract") if base else r"C:\Program Files\Tesseract-OCR"
    pytesseract.pytesseract.tesseract_cmd = os.path.join(folder, "tesseract.exe")
    os.environ["TESSDATA_PREFIX"] = os.path.join(folder, "tessdata")


def bluestacks_serial(log):
    """Включает ADB в настройках BlueStacks и узнаёт порт."""
    port = "5555"
    try:
        with open(CONF, encoding="utf-8") as f:
            text = f.read()
        found = re.search(r'status\.adb_port="(\d+)"', text)
        port = found[1] if found else port
        if 'bst.enable_adb_access="0"' in text:
            with open(CONF, "w", encoding="utf-8") as f:
                f.write(text.replace('bst.enable_adb_access="0"', 'bst.enable_adb_access="1"'))
            log("Включил ADB. Полностью закройте BlueStacks и откройте снова.")
    except OSError as e:
        log(f"Настройки BlueStacks недоступны: {e}")
    return f"127.0.0.1:{port}"


class Worker(QThread):
    log = Signal(str)

    def __init__(self, task):
        super().__init__()
        self.task, self.stop = task, threading.Event()

    def run(self):
        try:
            setup_ocr()
            device = Device(ADB, bluestacks_serial(self.log.emit))
            if not device.connect():
                self.log.emit("Нет связи с BlueStacks. Запустите его и игру.")
                return
            storage = JsonStorage(os.path.join(os.getenv("APPDATA", "."), "AFK"))
            game = Game(device, storage, storage.load("shadows", DEFAULTS),
                        log=self.log.emit, stop=self.stop)
            getattr(game, self.task)()
        except Stopped:
            self.log.emit("Остановлено")
        except Exception as e:
            self.log.emit(f"Ошибка: {e}")


class Panel(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Автоматизация")
        self.resize(460, 520)
        self.worker = None
        layout = QVBoxLayout(self)
        for title, task in (("Территория испытаний", "territory"), ("Квесты", "quests"),
                            ("Рекрут", "recruit"), ("Синтез", "synth")):
            b = QPushButton(title)
            b.clicked.connect(lambda _=False, t=task: self.start(t))
            layout.addWidget(b)
        stop = QPushButton("Стоп")
        stop.clicked.connect(lambda: self.worker and self.worker.stop.set())
        layout.addWidget(stop)
        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        layout.addWidget(self.console)

    def start(self, task):
        if self.worker and self.worker.isRunning():
            self.console.appendPlainText("Сначала нажмите «Стоп»")
            return
        if task == "recruit" and QMessageBox.question(
                self, "Рекрут", "Обновление списка тратит золото. Продолжить?") != QMessageBox.Yes:
            return
        self.worker = Worker(task)
        self.worker.log.connect(self.console.appendPlainText)
        self.worker.start()


def install():
    original = QMainWindow.show

    def show(window):
        if not hasattr(window, "_auto_panel"):
            window._auto_panel = Panel(window)
            bar = QToolBar()
            bar.setMovable(False)
            bar.addAction("⚙ Автоматизация", window._auto_panel.show)
            window.addToolBar(bar)
        original(window)

    QMainWindow.show = show
