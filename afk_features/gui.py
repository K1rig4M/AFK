import threading

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (QCheckBox, QFormLayout, QGroupBox, QHBoxLayout, QLineEdit,
                               QPlainTextEdit, QPushButton, QSpinBox, QVBoxLayout, QWidget)

from . import config
from .device import Stopped
from .tasks import Bot


class Worker(QThread):
    log = Signal(str)

    def __init__(self, cfg, task):
        super().__init__()
        self.cfg, self.task = cfg, task
        self.stop_evt = threading.Event()

    def run(self):
        bot = Bot(self.cfg, log=self.log.emit, stop=self.stop_evt)
        try:
            if not bot.d.connect():
                self.log.emit("✖ Не удалось подключиться к BlueStacks (ADB)")
                return
            getattr(bot, self.task)()
        except Stopped:
            self.log.emit("■ Остановлено пользователем")
        except Exception as e:
            self.log.emit(f"✖ Ошибка: {e!r}")


class FeaturesPanel(QWidget):
    """Встраиваемая панель: layout.addWidget(FeaturesPanel())"""

    def __init__(self, cfg=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("AFK — автоматизация")
        self.cfg = cfg or config.load()
        self.worker = None
        lay = QVBoxLayout(self)

        box = QGroupBox("Настройки")
        form = QFormLayout(box)
        self.serial = QLineEdit(self.cfg["serial"])
        self.adb = QLineEdit(self.cfg["adb_path"])
        self.wait = QSpinBox()
        self.wait.setRange(1, 120)
        self.wait.setValue(self.cfg["territory"]["battle_wait"])
        self.rewards = QLineEdit(",".join(map(str, self.cfg["recruit"]["allowed_rewards"])))
        self.event = QCheckBox("Ивент (цена задания 1800 вместо 2000)")
        self.event.setChecked(self.cfg["recruit"]["event_mode"])
        self.paid = QCheckBox("Разрешить платные кнопки квестов (золото)")
        self.paid.setChecked(self.cfg["quests"]["allow_paid"])
        form.addRow("ADB serial:", self.serial)
        form.addRow("Путь к ADB:", self.adb)
        form.addRow("Ожидание боя, сек:", self.wait)
        form.addRow("Награды рекрута:", self.rewards)
        form.addRow(self.event)
        form.addRow(self.paid)
        lay.addWidget(box)

        row = QHBoxLayout()
        for text, task in (("Территория", "territory"), ("Квесты", "quests"),
                           ("Рекрут", "recruit"), ("Синтез", "synth"),
                           ("Всё по порядку", "run_all")):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, t=task: self.start(t))
            row.addWidget(b)
        stop = QPushButton("■ Стоп")
        stop.clicked.connect(self.stop)
        row.addWidget(stop)
        lay.addLayout(row)

        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        lay.addWidget(self.console)

    def _apply(self):
        c = self.cfg
        c["serial"], c["adb_path"] = self.serial.text().strip(), self.adb.text().strip()
        c["territory"]["battle_wait"] = self.wait.value()
        try:
            c["recruit"]["allowed_rewards"] = [int(x) for x in self.rewards.text().split(",") if x.strip()]
        except ValueError:
            self.console.appendPlainText("✖ Награды: введите числа через запятую")
        c["recruit"]["event_mode"] = self.event.isChecked()
        c["quests"]["allow_paid"] = self.paid.isChecked()
        config.save(c)

    def start(self, task):
        if self.worker and self.worker.isRunning():
            return self.console.appendPlainText("Уже выполняется задача — нажмите «Стоп»")
        self._apply()
        self.worker = Worker(self.cfg, task)
        self.worker.log.connect(self.console.appendPlainText)
        self.worker.start()

    def stop(self):
        if self.worker:
            self.worker.stop_evt.set()
