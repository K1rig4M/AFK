import sys
import time
from PySide6.QtWidgets import QApplication, QSplashScreen, QLabel, QVBoxLayout, QWidget
from PySide6.QtCore import Qt, QThread, Signal
import updater

class SplashWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(400, 200)
        self.setStyleSheet("background-color: #0B0914; border: 2px solid #7B2CBF; border-radius: 15px;")
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        self.title = QLabel("K1rig4M")
        self.title.setStyleSheet("color: #7B2CBF; font-size: 28px; font-weight: 900; letter-spacing: 3px; border: none;")
        self.title.setAlignment(Qt.AlignCenter)
        self.status = QLabel("Проверка обновлений...")
        self.status.setStyleSheet("color: gray; font-size: 12px; border: none;")
        self.status.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.title)
        layout.addWidget(self.status)

    def set_status(self, text):
        self.status.setText(text)
        QApplication.processEvents()

class UpdateThread(QThread):
    finished = Signal(str, str)
    def run(self):
        status, msg = updater.check_and_update()
        self.finished.emit(status, msg)

def run_splash_and_update():
    app = QApplication.instance() or QApplication(sys.argv)
    splash = SplashWidget()
    screen = app.primaryScreen().geometry()
    splash.move(screen.center() - splash.rect().center())
    splash.show()
    
    updater_thread = UpdateThread()
    
    def on_update_finished(status, msg):
        splash.set_status(msg)
        time.sleep(1.5)
        splash.close()
        if status == "updated":
            import os
            os.execl(sys.executable, sys.executable, *sys.argv)
        else:
            from gui import run as run_gui
            run_gui()
    
    updater_thread.finished.connect(on_update_finished)
    updater_thread.start()
    app.exec()
