import sys
import random
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QSpinBox, QComboBox,
    QDialog, QFormLayout, QMessageBox, QFrame, QScrollArea, QTextEdit
)
from PySide6.QtCore import Qt, QTimer, QThread, Signal, QPointF, QPropertyAnimation, QEasingCurve, QPoint
from PySide6.QtGui import QPainter, QColor, QBrush, QKeySequence, QShortcut, QFont
from accounts import load_accounts, add_account, remove_account
import bluestacks
import config
import farming

THEMES = {
    "violet": {"name": "Фиолетовый вайб", "bg_main": "#0B0914", "sidebar_bg": "#110A1A", "accent": "#7B2CBF", "border": "#4A1B7A", "console_bg": "#0A0A10"}
}
CURRENT_THEME = "violet"
def get_colors(): return THEMES[CURRENT_THEME]

class SnowFlake:
    def __init__(self, w, h):
        self.x = random.randint(0, w); self.y = random.randint(-h, h)
        self.size = random.uniform(2, 5); self.speed = random.uniform(0.5, 1.5)
        self.wind = random.uniform(-0.3, 0.3); self.opacity = random.uniform(0.2, 0.7)
        self.color = QColor(get_colors()["accent"])
    def update(self, w, h):
        self.y += self.speed; self.x += self.wind
        if self.y > h: self.y = -10; self.x = random.randint(0, w)

class SnowWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.flakes = []; self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_snow); self.timer.start(30)
    def resizeEvent(self, e):
        super().resizeEvent(e); self.flakes = [SnowFlake(self.width(), self.height()) for _ in range(60)]
    def update_snow(self):
        if not self.flakes: self.flakes = [SnowFlake(self.width(), self.height()) for _ in range(60)]
        for f in self.flakes: f.update(self.width(), self.height())
        self.update()
    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        for f in self.flakes:
            f.color.setAlphaF(f.opacity); p.setBrush(QBrush(f.color)); p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(f.x, f.y), f.size, f.size)

class DeleteConfirmDialog(QDialog):
    def __init__(self, name, parent=None):
        super().__init__(parent); c = get_colors()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(300, 150)
        container = QWidget(self); container.setGeometry(0, 0, 300, 150)
        container.setStyleSheet(f"QWidget {{ background-color: {c['bg_main']}; border-radius: 12px; }}")
        l = QVBoxLayout(container); l.setContentsMargins(20, 20, 20, 20); l.setSpacing(15)
        lbl = QLabel(f"Удалить аккаунт {name}?"); lbl.setAlignment(Qt.AlignCenter); lbl.setStyleSheet("font-size: 14px; font-weight: 500; color: white; border: none;")
        l.addWidget(lbl)
        bl = QHBoxLayout()
        cb = QPushButton("Отмена"); cb.setStyleSheet("background: transparent; color: white; border: none; padding: 6px 15px;"); cb.clicked.connect(self.reject)
        db = QPushButton("Удалить"); db.setStyleSheet("background: #FF5555; color: white; border: none; border-radius: 6px; padding: 6px 15px; font-weight: bold;"); db.clicked.connect(self.accept)
        bl.addStretch(); bl.addWidget(cb); bl.addWidget(db); l.addLayout(bl)

class AddAccountDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent); c = get_colors()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumWidth(380)
        container = QWidget(self)
        container.setStyleSheet(f"QWidget {{ background-color: {c['bg_main']}; border-radius: 12px; border: 1px solid {c['border']}; }}")
        main_l = QVBoxLayout(self); main_l.setContentsMargins(0, 0, 0, 0); main_l.addWidget(container)
        inner_l = QVBoxLayout(container); inner_l.setContentsMargins(25, 25, 25, 25); inner_l.setSpacing(20)
        
        self.name_edit = QLineEdit(); self.name_edit.setPlaceholderText("Например: main_acc")
        self.name_edit.setStyleSheet(f"background: {c['sidebar_bg']}; border: 1px solid {c['border']}; border-radius: 6px; padding: 8px; color: white; font-size: 14px;")
        
        self.port_spin = QSpinBox(); self.port_spin.setRange(0, 65535); self.port_spin.setValue(0)
        self.port_spin.setSpecialValueText("авто (из настроек BlueStacks)")
        self.port_spin.setStyleSheet(f"background: {c['sidebar_bg']}; border: 1px solid {c['border']}; border-radius: 6px; padding: 8px; color: white; font-size: 14px;")
        
        # Список окон берём из bluestacks.conf: показываем имя из менеджера, храним внутреннее (Pie64_5)
        self.instance_edit = QComboBox(); self.instance_edit.setEditable(True)
        for inst in bluestacks.list_instances():
            port = f", порт {inst['port']}" if inst["port"] else ""
            self.instance_edit.addItem(f"{inst['display']}  ({inst['name']}{port})", inst["name"])
        self.instance_edit.lineEdit().setPlaceholderText("Pie64_1 или BlueStacks App Player 1")
        self.instance_edit.setStyleSheet(f"background: {c['sidebar_bg']}; border: 1px solid {c['border']}; border-radius: 6px; padding: 8px; color: white; font-size: 14px;")
        
        form = QFormLayout(); form.setSpacing(15)
        form.addRow(QLabel("Имя аккаунта"), self.name_edit)
        form.addRow(QLabel("Окно BlueStacks"), self.instance_edit)
        form.addRow(QLabel("Порт (запасной)"), self.port_spin)
        form.setLabelAlignment(Qt.AlignLeft)
        for lbl in [form.labelForField(self.name_edit), form.labelForField(self.port_spin), form.labelForField(self.instance_edit)]: lbl.setStyleSheet("color: white; border: none;")
            
        inner_l.addLayout(form)
        line = QFrame(); line.setFrameShape(QFrame.HLine); line.setStyleSheet("background: gray; border: none; height: 1px;"); inner_l.addWidget(line)
        info = QLabel("Окно выбирается из списка инстансов BlueStacks. Порт определяется автоматически при каждом запуске — вручную указывай, только если авто не работает.\nВ настройках КАЖДОГО окна включи: Дополнительно → Android Debug Bridge.")
        info.setWordWrap(True); info.setStyleSheet("color: gray; font-size: 12px; border: none;"); inner_l.addWidget(info)
        
        bl = QHBoxLayout(); bl.setSpacing(10)
        ok_btn = QPushButton("Создать"); ok_btn.setStyleSheet(f"background: {c['accent']}; color: white; border: none; border-radius: 6px; padding: 8px 20px; font-weight: bold;"); ok_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Отмена"); cancel_btn.setStyleSheet("background: transparent; color: white; border: 1px solid gray; border-radius: 6px; padding: 8px 20px;"); cancel_btn.clicked.connect(self.reject)
        bl.addStretch(); bl.addWidget(cancel_btn); bl.addWidget(ok_btn); inner_l.addLayout(bl)
        
    def get_data(self):
        cb = self.instance_edit
        text = cb.currentText().strip()
        idx = cb.currentIndex()
        # если текст совпадает с пунктом списка — берём внутреннее имя, иначе то, что ввели руками
        if idx >= 0 and cb.itemText(idx) == text:
            instance = cb.itemData(idx)
        else:
            found = bluestacks.resolve_instance(text)
            instance = found["name"] if found else text
        return self.name_edit.text().strip(), self.port_spin.value(), instance

class BotWorker(QThread):
    """Один поток = один аккаунт = одно окно BlueStacks. Потоки работают параллельно."""
    log_signal = Signal(str)
    finished_signal = Signal(str, bool, str)   # имя аккаунта, успех, сообщение

    def __init__(self, account):
        super().__init__()
        self.acc = account
        self._stop = False

    def stop(self): self._stop = True

    def run(self):
        name = self.acc["name"]
        log = lambda m: self.log_signal.emit(f"[{name}] {m}")
        try:
            ok, msg, serial = bluestacks.start_account(
                self.acc.get("instance", ""), self.acc.get("port", 0),
                log=log, stop_check=lambda: self._stop)
            if ok:
                log(msg)
                farming.farm_account(serial, log=log, stop_check=lambda: self._stop)
            self.finished_signal.emit(name, ok, msg)
        except Exception as e:
            self.finished_signal.emit(name, False, f"Сбой: {e}")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Tanks Farm"); self.resize(1050, 720)
        self.accounts = load_accounts(); self.sidebar_visible = True
        self.workers = {}          # имя аккаунта -> BotWorker
        self.status_labels = {}    # имя аккаунта -> QLabel на странице аккаунта
        QShortcut(QKeySequence(Qt.Key_F11), self).activated.connect(self.toggle_fullscreen)
        
        self.central_widget = QWidget(); self.setCentralWidget(self.central_widget)
        self.content_area = QWidget(self.central_widget)
        self.content_area.setGeometry(0, 0, self.width(), self.height())
        self.content_area.setObjectName("contentArea")
        self.snow_widget = SnowWidget(self.content_area)
        self.snow_widget.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.snow_widget.lower()
        
        self.main_content_layout = QVBoxLayout(self.content_area)
        self.main_content_layout.setContentsMargins(260, 40, 40, 20)
        
        self.content_layout = QVBoxLayout()
        self.main_content_layout.addLayout(self.content_layout, 7)
        
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setFont(QFont("Consolas, Ubuntu Mono, monospace", 10))
        self.console.setStyleSheet(f"background-color: {get_colors()['console_bg']}; color: #a0a0a0; border: 1px solid #333; border-radius: 8px; padding: 10px;")
        self.main_content_layout.addWidget(self.console, 3)

        self.pages = {}
        self._create_default_pages()

        self.sidebar = QWidget(self.central_widget)
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setGeometry(0, 0, 240, self.height())
        
        self.sidebar_anim = QPropertyAnimation(self.sidebar, b"pos")
        self.sidebar_anim.setDuration(400); self.sidebar_anim.setEasingCurve(QEasingCurve.OutCubic)

        sl = QVBoxLayout(self.sidebar); sl.setContentsMargins(20, 20, 20, 20); sl.setSpacing(6)
        hl = QHBoxLayout()
        self.toggle_btn = QPushButton("<<"); self.toggle_btn.setFixedSize(24, 24)
        self.toggle_btn.setStyleSheet("background: transparent; color: gray; border: none; font-weight: bold;"); self.toggle_btn.clicked.connect(self.toggle_sidebar)
        hl.addWidget(self.toggle_btn); hl.addStretch(); sl.addLayout(hl)
        
        self.title_label = QLabel("TANKS FARM"); self.title_label.setStyleSheet("color: #7B2CBF; font-size: 22px; font-weight: 900; letter-spacing: 2px; border: none;"); sl.addWidget(self.title_label)
        self.sub_label = QLabel(""); self.sub_label.setStyleSheet("color: gray; font-size: 10px; font-weight: bold; letter-spacing: 4px; margin-bottom: 15px; border: none;"); sl.addWidget(self.sub_label)
        
        self.tabs_layout = QVBoxLayout(); self.tabs_layout.setSpacing(4)
        self.btn_today = self.create_nav_btn("Сегодня"); self.btn_queue = self.create_nav_btn("Очередь")
        self.btn_autostart = self.create_nav_btn("Авто-запуск"); self.btn_settings = self.create_nav_btn("Настройки")
        for b in [self.btn_today, self.btn_queue, self.btn_autostart, self.btn_settings]: self.tabs_layout.addWidget(b)
        sl.addLayout(self.tabs_layout); sl.addStretch()
        
        self.start_btn = QPushButton("Запустить ботов"); self.start_btn.setObjectName("startBtn"); self.start_btn.setFixedHeight(50); self.start_btn.clicked.connect(self.on_start_bots); sl.addWidget(self.start_btn)
        self.add_acc_btn = QPushButton("Добавить аккаунт"); self.add_acc_btn.setObjectName("addBtn"); self.add_acc_btn.setFixedHeight(42); self.add_acc_btn.clicked.connect(self.on_add_account); sl.addWidget(self.add_acc_btn)

        self.restore_btn = QPushButton(">>", self.central_widget); self.restore_btn.setFixedSize(40, 26); self.restore_btn.move(20, 20); self.restore_btn.hide(); self.restore_btn.clicked.connect(self.toggle_sidebar)

        self.btn_today.clicked.connect(lambda: self.switch_page("today")); self.btn_queue.clicked.connect(lambda: self.switch_page("queue"))
        self.btn_autostart.clicked.connect(lambda: self.switch_page("autostart")); self.btn_settings.clicked.connect(lambda: self.switch_page("settings"))
        
        self.switch_page("today"); self.apply_theme(); self.load_dynamic_accounts()
        self.log("Добро пожаловать!")

    def log(self, msg): self.console.append(f"> {msg}")

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.content_area.setGeometry(0, 0, self.width(), self.height())
        self.snow_widget.setGeometry(0, 0, self.content_area.width(), self.content_area.height())
        self.sidebar.setGeometry(self.sidebar.x(), 0, 240, self.height())

    def toggle_sidebar(self):
        if self.sidebar_visible:
            self.sidebar_anim.setStartValue(QPoint(0, 0)); self.sidebar_anim.setEndValue(QPoint(-240, 0))
            self.toggle_btn.setText(">>"); self.restore_btn.show(); self.restore_btn.raise_()
            self.main_content_layout.setContentsMargins(40, 40, 40, 20); self.sidebar_visible = False
        else:
            self.sidebar_anim.setStartValue(QPoint(-240, 0)); self.sidebar_anim.setEndValue(QPoint(0, 0))
            self.toggle_btn.setText("<<"); self.restore_btn.hide()
            self.main_content_layout.setContentsMargins(260, 40, 40, 20); self.sidebar_visible = True
        self.sidebar_anim.start()

    def toggle_fullscreen(self):
        if self.isFullScreen(): self.showNormal()
        else: self.showFullScreen()

    def create_nav_btn(self, text):
        b = QPushButton(text); b.setCheckable(True); b.setObjectName("navBtn"); b.setFixedHeight(38); return b

    def _create_default_pages(self):
        for name, title in [("today", "Сегодня"), ("queue", "Очередь"), ("autostart", "Авто-запуск"), ("settings", "Настройки")]:
            w = QWidget(); v = QVBoxLayout(w); v.addWidget(self.create_header(title))
            v.addStretch()
            self.pages[name] = w; self.content_layout.addWidget(w); w.hide()

    def create_header(self, text):
        lbl = QLabel(text); lbl.setStyleSheet("font-size: 24px; font-weight: bold; color: white; margin-bottom: 20px; border: none;"); return lbl

    def load_dynamic_accounts(self):
        for acc in self.accounts: self.add_account_tab(acc)

    def _instance_title(self, instance):
        d = bluestacks.resolve_instance(instance)
        return f"{d['display']} ({d['name']})" if d else f"{instance} — не найдено в BlueStacks!"

    def add_account_tab(self, acc):
        name = acc["name"]; instance = acc.get("instance", ""); port = acc.get("port", 0)
        btn = self.create_nav_btn(name); btn.setProperty("is_account", True)
        btn.clicked.connect(lambda checked=False, n=name: self.switch_account_page(n)); self.tabs_layout.addWidget(btn)
        w = QWidget(); v = QVBoxLayout(w)
        hl = QHBoxLayout(); hl.addWidget(self.create_header(name)); hl.addStretch()
        rb = QPushButton("Запустить"); rb.setObjectName("addBtn"); rb.setFixedHeight(30); rb.setCursor(Qt.PointingHandCursor)
        rb.clicked.connect(lambda checked=False, n=name: self.start_account(n)); hl.addWidget(rb)
        db = QPushButton("Удалить"); db.setObjectName("delBtn"); db.setCursor(Qt.PointingHandCursor)
        db.clicked.connect(lambda checked=False, n=name: self.delete_account(n)); hl.addWidget(db); v.addLayout(hl)
        port_txt = str(port) if port else "авто"
        info = QLabel(f"Окно: {self._instance_title(instance)} | Порт: {port_txt}"); info.setStyleSheet("color: gray; font-size: 14px; border: none;"); v.addWidget(info)
        st = QLabel("Статус: остановлен"); st.setStyleSheet("color: gray; font-size: 14px; border: none;"); v.addWidget(st)
        self.status_labels[name] = st
        v.addStretch()
        self.pages[f"acc_{name}"] = w; self.content_layout.addWidget(w); w.hide()

    def delete_account(self, name):
        if name in self.workers and self.workers[name].isRunning():
            QMessageBox.warning(self, "Ошибка", "Аккаунт сейчас работает — дождись окончания."); return
        if DeleteConfirmDialog(name, self).exec():
            remove_account(name); self.accounts = load_accounts(); pn = f"acc_{name}"
            self.status_labels.pop(name, None)
            if pn in self.pages: self.pages[pn].deleteLater(); del self.pages[pn]
            for i in range(self.tabs_layout.count()):
                w = self.tabs_layout.itemAt(i).widget()
                if isinstance(w, QPushButton) and w.text() == name: w.deleteLater(); break
            self.switch_page("today")

    def switch_page(self, name):
        for i in range(self.tabs_layout.count()):
            w = self.tabs_layout.itemAt(i).widget()
            if isinstance(w, QPushButton): w.setChecked(False)
        for p in self.pages.values(): p.hide()
        self.pages[name].show()
        if name == "today": self.btn_today.setChecked(True)
        elif name == "queue": self.btn_queue.setChecked(True)
        elif name == "autostart": self.btn_autostart.setChecked(True)
        elif name == "settings": self.btn_settings.setChecked(True)

    def switch_account_page(self, name):
        for i in range(self.tabs_layout.count()):
            w = self.tabs_layout.itemAt(i).widget()
            if isinstance(w, QPushButton): w.setChecked(False)
        for p in self.pages.values(): p.hide()
        pn = f"acc_{name}"
        if pn in self.pages: self.pages[pn].show()
        for i in range(self.tabs_layout.count()):
            w = self.tabs_layout.itemAt(i).widget()
            if isinstance(w, QPushButton) and w.text() == name: w.setChecked(True); break

    def on_add_account(self):
        d = AddAccountDialog(self)
        if d.exec():
            name, port, instance = d.get_data()
            if name and instance:
                ok, msg = add_account(name, port, instance)
                if ok:
                    self.accounts = load_accounts()
                    acc = next(a for a in self.accounts if a["name"] == name)
                    self.add_account_tab(acc); self.switch_account_page(name)
                    self.log(f"Добавлен: {name} (окно {self._instance_title(instance)})")
                else: QMessageBox.warning(self, "Ошибка", msg)

    def _set_status(self, name, text, color="gray"):
        lbl = self.status_labels.get(name)
        if lbl: lbl.setText(f"Статус: {text}"); lbl.setStyleSheet(f"color: {color}; font-size: 14px; border: none;")

    def _update_start_btn(self):
        running = sum(1 for w in self.workers.values() if w.isRunning())
        self.start_btn.setText(f"Работают: {running}" if running else "Запустить ботов")

    def start_account(self, name):
        if name in self.workers and self.workers[name].isRunning():
            self.log(f"[{name}] уже запущен"); return
        acc = next((a for a in load_accounts() if a["name"] == name), None)
        if not acc: return
        worker = BotWorker(acc)
        worker.log_signal.connect(self.log)
        worker.finished_signal.connect(self.on_bot_finished)
        self.workers[name] = worker
        self._set_status(name, "запуск...", "#E0C060")
        worker.start()
        self._update_start_btn()

    def on_start_bots(self):
        accs = load_accounts()
        if not accs:
            QMessageBox.warning(self, "Ошибка", "Сначала добавьте аккаунт!"); return
        for acc in accs:          # все окна параллельно; старт самих окон разнесён по времени в bluestacks.py
            self.start_account(acc["name"])

    def on_bot_finished(self, name, success, msg):
        self.log(f"[{name}] {'УСПЕХ' if success else 'ОШИБКА'}: {msg}")
        self._set_status(name, msg, "#55CC77" if success else "#FF5555")
        self._update_start_btn()

    def closeEvent(self, e):
        for w in self.workers.values(): w.stop()
        for w in self.workers.values(): w.wait(3000)
        super().closeEvent(e)

    def apply_theme(self):
        c = get_colors()
        qss_sidebar = f"QWidget#sidebar {{ background-color: {c['sidebar_bg']}; border-right: 1px solid {c['border']}; border-top-right-radius: 16px; border-bottom-right-radius: 16px; border-left: none; border-top: none; border-bottom: none; }}"
        self.sidebar.setStyleSheet(qss_sidebar)
        self.console.setStyleSheet(f"background-color: {c['console_bg']}; color: #a0a0a0; border: 1px solid {c['border']}; border-radius: 8px; padding: 10px;")
        self.restore_btn.setStyleSheet(f"QPushButton {{ background: {c['sidebar_bg']}; color: {c['accent']}; border: none; font-weight: bold; font-size: 16px; }}")
        self.title_label.setStyleSheet(f"color: {c['accent']}; font-size: 22px; font-weight: 900; letter-spacing: 2px; border: none;")
        
        self.setStyleSheet(f"""
            QMainWindow {{ background-color: {c['bg_main']}; }}
            QWidget#contentArea {{ background-color: transparent; }}
            QPushButton#navBtn {{ background: transparent; color: gray; text-align: left; padding-left: 15px; border: none; border-radius: 6px; font-size: 14px; font-weight: 500; }}
            QPushButton#navBtn:hover {{ background: rgba(255,255,255,0.05); color: white; }}
            QPushButton#navBtn:checked {{ background: {c['accent']}; color: white; font-weight: 600; }}
            QPushButton#startBtn {{ background: {c['accent']}; color: white; border: none; border-radius: 6px; font-weight: bold; font-size: 14px; }}
            QPushButton#startBtn:hover {{ background: {c['border']}; }}
            QPushButton#startBtn:disabled {{ background: gray; color: #ccc; }}
            QPushButton#addBtn {{ background: rgba(0,0,0,0.2); color: white; border: 1px solid {c['border']}; border-radius: 6px; font-weight: 600; font-size: 13px; }}
            QPushButton#addBtn:hover {{ background: {c['accent']}; }}
            QPushButton#delBtn {{ background: transparent; color: #FF5555; border: 1px solid #FF5555; border-radius: 4px; padding: 4px 12px; font-size: 12px; }}
            QPushButton#delBtn:hover {{ background: #FF5555; color: white; }}
        """)

_main_window = None

def show_main_window():
    """Вызывается из splash.py внутри уже работающего app.exec()."""
    global _main_window
    _main_window = MainWindow(); _main_window.show()
    return _main_window

def run():
    app = QApplication.instance() or QApplication([])
    show_main_window(); app.exec()

if __name__ == "__main__":
    run()
