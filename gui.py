import sys
import random
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QSpinBox,
    QDialog, QFormLayout, QMessageBox, QFrame, QScrollArea, QTextEdit
)
from PySide6.QtCore import Qt, QTimer, QThread, Signal, QPointF, QPropertyAnimation, QEasingCurve, QPoint
from PySide6.QtGui import QPainter, QColor, QBrush, QKeySequence, QShortcut, QFont
from accounts import load_accounts, add_account, remove_account
import bluestacks
import config

THEMES = {
    "violet": {"name": "Фиолетовый вайб", "bg_main": "#0B0914", "sidebar_bg": "#110A1A", "accent": "#7B2CBF", "border": "#4A1B7A", "console_bg": "#0A0A10"},
    "sakura": {"name": "Сакура", "bg_main": "#140F11", "sidebar_bg": "#1E0F15", "accent": "#E55A8C", "border": "#6B2D43", "console_bg": "#0F0A0C"},
    "green": {"name": "Изумруд", "bg_main": "#0A120E", "sidebar_bg": "#08140F", "accent": "#27AE60", "border": "#1E5C42", "console_bg": "#080A09"},
    "cyber": {"name": "Киберпанк", "bg_main": "#0A0A0A", "sidebar_bg": "#120A0A", "accent": "#E67E22", "border": "#4D301C", "console_bg": "#050505"},
    "ocean": {"name": "Океан", "bg_main": "#060D14", "sidebar_bg": "#08101A", "accent": "#2980B9", "border": "#26507A", "console_bg": "#03060A"},
    "crimson": {"name": "Багровый", "bg_main": "#120A0A", "sidebar_bg": "#1A0808", "accent": "#C0392B", "border": "#6B2626", "console_bg": "#0A0505"},
    "gold": {"name": "Золото", "bg_main": "#12100A", "sidebar_bg": "#1A160A", "accent": "#D4AC0D", "border": "#6B5926", "console_bg": "#080705"},
    "mono": {"name": "Монохром", "bg_main": "#0A0A0A", "sidebar_bg": "#111111", "accent": "#95A5A6", "border": "#404040", "console_bg": "#000000"},
    "neon": {"name": "Неон", "bg_main": "#050510", "sidebar_bg": "#0A0514", "accent": "#C0392B", "border": "#6A1B9A", "console_bg": "#000000"},
    "sunset": {"name": "Закат", "bg_main": "#140C0A", "sidebar_bg": "#1A0E0B", "accent": "#D35400", "border": "#6B352C", "console_bg": "#0A0605"}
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

class BotWorker(QThread):
    log_signal = Signal(str)
    finished_signal = Signal(bool, str)

    def __init__(self, port):
        super().__init__()
        self.port = port

    def run(self):
        self.log_signal.emit(f"Запуск BlueStacks на порту {self.port}...")
        ok, msg = bluestacks.launch_bluestacks(self.port)
        if not ok:
            self.finished_signal.emit(False, msg)
            return
        
        self.log_signal.emit("Ожидание загрузки эмулятора (15 сек)...")
        import time
        time.sleep(15) 

        self.log_signal.emit("Запуск игры Тени Пика...")
        ok, msg = bluestacks.launch_game(self.port)
        if ok:
            self.finished_signal.emit(True, "Игра успешно запущена!")
        else:
            self.finished_signal.emit(False, f"Ошибка запуска игры: {msg}")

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
        self.instance_edit = QLineEdit(); self.instance_edit.setPlaceholderText("Например: Pie64")
        self.name_edit.setStyleSheet(f"background: {c['sidebar_bg']}; border: 1px solid {c['border']}; border-radius: 6px; padding: 8px; color: white; font-size: 14px;")
        self.port_spin = QSpinBox(); self.port_spin.setRange(5555, 65535); self.port_spin.setValue(5555)
        self.port_spin.setStyleSheet(f"background: {c['sidebar_bg']}; border: 1px solid {c['border']}; border-radius: 6px; padding: 8px; color: white; font-size: 14px;")
        
        form = QFormLayout(); form.setSpacing(15)
        form.addRow(QLabel("Имя аккаунта"), self.name_edit); form.addRow(QLabel("Порт BlueStacks"), self.port_spin)
        form.addRow(QLabel("Имя окна (Instance)"), self.instance_edit)
        form.setLabelAlignment(Qt.AlignLeft)
        for lbl in [form.labelForField(self.name_edit), form.labelForField(self.port_spin)]: lbl.setStyleSheet("color: white; border: none;")
            
        inner_l.addLayout(form)
        line = QFrame(); line.setFrameShape(QFrame.HLine); line.setStyleSheet("background: gray; border: none; height: 1px;"); inner_l.addWidget(line)
        info = QLabel("Порт — номер окна эмулятора (Настройки BlueStacks → Дополнительно → ADB port).")
        info.setWordWrap(True); info.setStyleSheet("color: gray; font-size: 12px; border: none;"); inner_l.addWidget(info)
        
        bl = QHBoxLayout(); bl.setSpacing(10)
        ok_btn = QPushButton("Создать"); ok_btn.setStyleSheet(f"background: {c['accent']}; color: white; border: none; border-radius: 6px; padding: 8px 20px; font-weight: bold;"); ok_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Отмена"); cancel_btn.setStyleSheet("background: transparent; color: white; border: 1px solid gray; border-radius: 6px; padding: 8px 20px;"); cancel_btn.clicked.connect(self.reject)
        bl.addStretch(); bl.addWidget(cancel_btn); bl.addWidget(ok_btn); inner_l.addLayout(bl)
        
    def get_data(self): return self.name_edit.text().strip(), self.port_spin.value(), self.instance_edit.text().strip()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Tanks Farm"); self.resize(1050, 720)
        self.accounts = load_accounts(); self.sidebar_visible = True
        self.bot_worker = None
        QShortcut(QKeySequence(Qt.Key_F11), self).activated.connect(self.toggle_fullscreen)
        
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        self.content_area = QWidget(self.central_widget)
        self.content_area.setGeometry(0, 0, self.width(), self.height())
        self.content_area.setObjectName("contentArea")
        self.snow_widget = SnowWidget(self.content_area)
        self.snow_widget.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.snow_widget.lower()
        
        # Основной Layout для контента и консоли
        self.main_content_layout = QVBoxLayout(self.content_area)
        self.main_content_layout.setContentsMargins(260, 40, 40, 20)
        
        self.content_layout = QVBoxLayout()
        self.main_content_layout.addLayout(self.content_layout, 7) # 70% высоты
        
        # ─── КОНСОЛЬ ───
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setFont(QFont("Consolas, Ubuntu Mono, monospace", 10))
        self.console.setPlaceholderText("Логи запуска...")
        self.console.setStyleSheet(f"background-color: #0A0A10; color: #a0a0a0; border: 1px solid #333; border-radius: 8px; padding: 10px;")
        self.main_content_layout.addWidget(self.console, 3) # 30% высоты

        self.pages = {}
        self._create_default_pages()

        self.sidebar = QWidget(self.central_widget)
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setGeometry(0, 0, 240, self.height())
        
        self.sidebar_anim = QPropertyAnimation(self.sidebar, b"pos")
        self.sidebar_anim.setDuration(400); self.sidebar_anim.setEasingCurve(QEasingCurve.OutCubic)

        sl = QVBoxLayout(self.sidebar)
        sl.setContentsMargins(20, 20, 20, 20); sl.setSpacing(6)
        
        hl = QHBoxLayout()
        self.toggle_btn = QPushButton("<<")
        self.toggle_btn.setFixedSize(24, 24)
        self.toggle_btn.setStyleSheet("background: transparent; color: gray; border: none; font-weight: bold;")
        self.toggle_btn.clicked.connect(self.toggle_sidebar)
        hl.addWidget(self.toggle_btn); hl.addStretch(); sl.addLayout(hl)
        
        self.title_label = QLabel("TANKS FARM"); self.title_label.setStyleSheet("color: white; font-size: 22px; font-weight: 900; letter-spacing: 2px; border: none;"); sl.addWidget(self.title_label)
        self.sub_label = QLabel(""); self.sub_label.setStyleSheet("color: gray; font-size: 10px; font-weight: bold; letter-spacing: 4px; margin-bottom: 15px; border: none;"); sl.addWidget(self.sub_label)
        
        self.tabs_layout = QVBoxLayout(); self.tabs_layout.setSpacing(4)
        self.btn_today = self.create_nav_btn("Сегодня"); self.btn_queue = self.create_nav_btn("Очередь")
        self.btn_autostart = self.create_nav_btn("Авто-запуск"); self.btn_settings = self.create_nav_btn("Настройки")
        for b in [self.btn_today, self.btn_queue, self.btn_autostart, self.btn_settings]: self.tabs_layout.addWidget(b)
        sl.addLayout(self.tabs_layout); sl.addStretch()
        
        self.start_btn = QPushButton("Запустить ботов")
        self.start_btn.setObjectName("startBtn")
        self.start_btn.setFixedHeight(50)
        self.start_btn.clicked.connect(self.on_start_bots)
        sl.addWidget(self.start_btn)

        self.add_acc_btn = QPushButton("Добавить аккаунт"); self.add_acc_btn.setObjectName("addBtn")
        self.add_acc_btn.setFixedHeight(42); self.add_acc_btn.clicked.connect(self.on_add_account); sl.addWidget(self.add_acc_btn)

        self.restore_btn = QPushButton(">>", self.central_widget)
        self.restore_btn.setFixedSize(40, 26)
        self.restore_btn.move(20, 20) 
        self.restore_btn.hide()
        self.restore_btn.clicked.connect(self.toggle_sidebar)

        self.btn_today.clicked.connect(lambda: self.switch_page("today")); self.btn_queue.clicked.connect(lambda: self.switch_page("queue"))
        self.btn_autostart.clicked.connect(lambda: self.switch_page("autostart")); self.btn_settings.clicked.connect(lambda: self.switch_page("settings"))
        
        self.switch_page("today"); self.apply_theme(); self.load_dynamic_accounts()
        
        self.log("Добро пожаловать в K1rig4M Auto Farm!")
        self.log("Добавьте аккаунт и нажмите 'Запустить ботов'.")

    def log(self, msg):
        self.console.append(f"> {msg}")

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.content_area.setGeometry(0, 0, self.width(), self.height())
        self.snow_widget.setGeometry(0, 0, self.content_area.width(), self.content_area.height())
        self.sidebar.setGeometry(self.sidebar.x(), 0, 240, self.height())

    def toggle_sidebar(self):
        if self.sidebar_visible:
            self.sidebar_anim.setStartValue(QPoint(0, 0))
            self.sidebar_anim.setEndValue(QPoint(-240, 0))
            self.toggle_btn.setText(">>") 
            self.restore_btn.show(); self.restore_btn.raise_()
            self.main_content_layout.setContentsMargins(40, 40, 40, 20)
            self.sidebar_visible = False
        else:
            self.sidebar_anim.setStartValue(QPoint(-240, 0))
            self.sidebar_anim.setEndValue(QPoint(0, 0))
            self.toggle_btn.setText("<<")
            self.restore_btn.hide()
            self.main_content_layout.setContentsMargins(260, 40, 40, 20)
            self.sidebar_visible = True
        self.sidebar_anim.start()

    def toggle_fullscreen(self):
        if self.isFullScreen(): self.showNormal()
        else: self.showFullScreen()

    def create_nav_btn(self, text):
        b = QPushButton(text); b.setCheckable(True); b.setObjectName("navBtn"); b.setFixedHeight(38); return b

    def _create_default_pages(self):
        for name, title in [("today", "Сегодня"), ("queue", "Очередь"), ("autostart", "Авто-запуск"), ("settings", "Настройки")]:
            w = QWidget(); v = QVBoxLayout(w); v.addWidget(self.create_header(title))
            if name == "settings":
                v.addWidget(QLabel("ТЕМА ОФОРМЛЕНИЯ"))
                scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.NoFrame); scroll.setStyleSheet("background: transparent;")
                tw = QWidget(); tl = QVBoxLayout(tw); tl.setContentsMargins(0, 10, 0, 0)
                for k, t in THEMES.items():
                    btn = QPushButton(t["name"]); btn.setFixedHeight(40)
                    btn.setStyleSheet(f"QPushButton {{ background: {t['sidebar_bg']}; color: white; border: 1px solid {t['border']}; border-radius: 6px; text-align: left; padding-left: 15px; }} QPushButton:hover {{ background: {t['accent']}; }}")
                    btn.clicked.connect(lambda checked, key=k: self.change_theme(key)); tl.addWidget(btn)
                scroll.setWidget(tw); v.addWidget(scroll)
            else: v.addStretch()
            self.pages[name] = w; self.content_layout.addWidget(w); w.hide()

    def change_theme(self, key):
        global CURRENT_THEME; CURRENT_THEME = key; self.apply_theme()
        self.snow_widget.flakes = [SnowFlake(self.snow_widget.width(), self.snow_widget.height()) for _ in range(60)]

    def create_header(self, text):
        lbl = QLabel(text); lbl.setStyleSheet("font-size: 24px; font-weight: bold; color: white; margin-bottom: 20px; border: none;"); return lbl

    def load_dynamic_accounts(self):
        for acc in self.accounts: self.add_account_tab(acc["name"], acc["port"])

    def add_account_tab(self, name, port, instance="Pie64"):
        btn = self.create_nav_btn(name); btn.setProperty("is_account", True)
        btn.clicked.connect(lambda checked, n=name, p=port: self.switch_account_page(n, p)); self.tabs_layout.addWidget(btn)
        w = QWidget(); v = QVBoxLayout(w)
        hl = QHBoxLayout(); hl.addWidget(self.create_header(name)); hl.addStretch()
        db = QPushButton("Удалить"); db.setObjectName("delBtn"); db.setCursor(Qt.PointingHandCursor)
        db.clicked.connect(lambda: self.delete_account(name, port)); hl.addWidget(db); v.addLayout(hl)
        info = QLabel(f"Порт: {port}"); info.setStyleSheet("color: gray; font-size: 14px; border: none;"); v.addWidget(info); v.addStretch()
        self.pages[f"acc_{port}"] = w; self.content_layout.addWidget(w); w.hide()

    def delete_account(self, name, port):
        if DeleteConfirmDialog(name, self).exec():
            remove_account(port)
            self.accounts = load_accounts() # <--- ОБНОВЛЕНИЕ
            pn = f"acc_{port}"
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

    def switch_account_page(self, name, port):
        for i in range(self.tabs_layout.count()):
            w = self.tabs_layout.itemAt(i).widget()
            if isinstance(w, QPushButton): w.setChecked(False)
        for p in self.pages.values(): p.hide()
        pn = f"acc_{port}"
        if pn in self.pages: self.pages[pn].show()
        for i in range(self.tabs_layout.count()):
            w = self.tabs_layout.itemAt(i).widget()
            if isinstance(w, QPushButton) and w.text() == name: w.setChecked(True); break

    def on_add_account(self):
        d = AddAccountDialog(self)
        if d.exec():
            name, port, instance = d.get_data()
            if name:
                ok, msg = add_account(name, port)
                if ok: 
                    self.accounts = load_accounts() # <--- ОБНОВЛЕНИЕ
                    self.add_account_tab(name, port, instance); self.switch_account_page(name, port)
                    self.log(f"Добавлен аккаунт: {name} (порт {port})")
                else: QMessageBox.warning(self, "Ошибка", msg)

    def on_start_bots(self):
        if self.bot_worker and self.bot_worker.isRunning():
            return
        current_accounts = load_accounts() # <--- БЕРЕМ СВЕЖИЕ
        if not current_accounts:
            QMessageBox.warning(self, "Ошибка", "Сначала добавьте хотя бы один аккаунт!")
            return

        acc = current_accounts[0] 
        port = acc["port"]
        
        self.start_btn.setText("Запуск...")
        self.start_btn.setEnabled(False)
        self.console.clear()

        self.bot_worker = BotWorker(port, instance)
        self.bot_worker.log_signal.connect(self.log)
        self.bot_worker.finished_signal.connect(self.on_bot_finished)
        self.bot_worker.start()

    def on_bot_finished(self, success, msg):
        self.start_btn.setText("Запустить ботов")
        self.start_btn.setEnabled(True)
        if success:
            self.log(f"УСПЕХ: {msg}")
            QMessageBox.information(self, "Успех", msg)
        else:
            self.log(f"ОШИБКА: {msg}")
            QMessageBox.critical(self, "Ошибка", msg)

    def apply_theme(self):
        c = get_colors()
        
        qss_sidebar = f"QWidget#sidebar {{ background-color: {c['sidebar_bg']}; border-right: 1px solid {c['border']}; border-top-right-radius: 16px; border-bottom-right-radius: 16px; border-left: none; border-top: none; border-bottom: none; }}"
        self.sidebar.setStyleSheet(qss_sidebar)
        
        self.console.setStyleSheet(f"background-color: {c['console_bg']}; color: #a0a0a0; border: 1px solid {c['border']}; border-radius: 8px; padding: 10px;")
        
        self.restore_btn.setStyleSheet(f"QPushButton {{ background: {c['sidebar_bg']}; color: {c['accent']}; border: none; font-weight: bold; font-size: 16px; }}")
        self.title_label.setStyleSheet(f"color: {c['accent']}; font-size: 22px; font-weight: 900; letter-spacing: 2px; border: none;")
        self.sub_label.setStyleSheet(f"color: gray; font-size: 10px; font-weight: bold; letter-spacing: 4px; margin-bottom: 15px; border: none;")
        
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

def run():
    app = QApplication.instance() or QApplication([]); app.setFont(QApplication.font())
    w = MainWindow(); w.show(); app.exec()

if __name__ == "__main__":
    run()
