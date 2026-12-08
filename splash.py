import sys
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget
from PySide6.QtCore import Qt, QThread, Signal, QTimer
import updater

class SplashWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(600, 300) # Сделали больше
        self.setStyleSheet("background-color: #0B0914; border: 3px solid #7B2CBF; border-radius: 20px;")
        
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        
        # Убрали ник и AUTO FARM, оставили просто заголовок
        self.title = QLabel("TANKS FARM")
        self.title.setStyleSheet("color: #7B2CBF; font-size: 42px; font-weight: 900; letter-spacing: 5px; border: none;")
        self.title.setAlignment(Qt.AlignCenter)
        
        self.status = QLabel("Проверка обновлений...")
        self.status.setStyleSheet("color: #a0a0a0; font-size: 16px; margin-top: 20px; border: none;")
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
        QTimer.singleShot(1200, lambda: start_gui(splash))

    def start_gui(splash):
        # Модули ещё не импортированы, поэтому свежие файлы из updates/ подхватятся без перезапуска
        try:
            import gui
            gui.show_main_window()
            splash.close()  # закрываем ПОСЛЕ показа главного окна, иначе Qt решит, что окон нет, и выйдет
        except Exception:
            import traceback
            error_msg = traceback.format_exc()
            print(error_msg)
            splash.hide()
            from PySide6.QtWidgets import QMessageBox
            msg_box = QMessageBox()
            msg_box.setWindowTitle("Ошибка GUI")
            msg_box.setText("Не удалось запустить интерфейс! Удалите папку updates рядом с exe и попробуйте снова.")
            msg_box.setDetailedText(error_msg)
            msg_box.exec()
            app.quit()

    updater_thread.finished.connect(on_update_finished)
    updater_thread.start()
    app.exec()
