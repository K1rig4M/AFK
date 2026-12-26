import os
import sys

from PySide6.QtCore import Qt, QThread, Signal, QTimer, QRectF, QPointF, QElapsedTimer
from PySide6.QtGui import (QPainter, QColor, QPen, QLinearGradient, QPainterPath, QFont,
                           QFontDatabase, QPixmap)
from PySide6.QtWidgets import QApplication, QWidget

import updater

W, H, RADIUS = 800, 450, 26
BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def load_font(name, fallback="Segoe UI"):
    font_id = QFontDatabase.addApplicationFont(os.path.join(BASE, "assets", "fonts", name))
    families = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
    return families[0] if families else fallback


def find_art():
    folder = os.path.join(BASE, "assets")
    images = [os.path.join(folder, n) for n in os.listdir(folder)
              if n.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
              and not any(x in n.lower() for x in ("icon", "logo", "snow"))] if os.path.isdir(folder) else []
    own = [p for p in images if os.path.basename(p) != "splash.jpg"]
    return max(own or images, key=os.path.getsize, default="")


class SplashWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.SplashScreen)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(W, H)
        self.art = QPixmap(find_art())
        self.title_font = load_font("Comfortaa.ttf")
        self.text_font = load_font("Manrope.ttf")
        self.clock = QElapsedTimer()
        self.clock.start()
        self.status = "Проверка обновлений"
        self.progress = 0.0
        self.target = 0.7
        self.opacity = 0.0
        self.fading_out = False
        self.on_faded = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)

    def set_status(self, text):
        self.status = text

    def finish(self, text, callback):
        self.set_status(text)
        self.target = 1.0
        QTimer.singleShot(1500, callback)

    def fade_out(self, callback=None):
        self.fading_out = True
        self.on_faded = callback

    def _tick(self):
        self.opacity = max(0.0, self.opacity - .06) if self.fading_out else min(1.0, self.opacity + .04)
        self.setWindowOpacity(self.opacity)
        if self.fading_out and self.opacity == 0.0:
            self.timer.stop()
            self.close()
            if self.on_faded:
                self.on_faded()
            return
        self.progress += (self.target - self.progress) * (.05 if self.target == 1.0 else .012)
        self.update()

    def paintEvent(self, event):
        t = self.clock.elapsed() / 1000.0
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
        card = QRectF(0, 0, W, H)
        path = QPainterPath()
        path.addRoundedRect(card, RADIUS, RADIUS)
        p.setClipPath(path)
        p.fillRect(card, QColor("#2A2148"))
        if not self.art.isNull():
            scale = max(W / self.art.width(), H / self.art.height()) * (1.04 - .04 * min(1.0, t / 4))
            w, h = self.art.width() * scale, self.art.height() * scale
            p.drawPixmap(QRectF((W - w) / 2, (H - h) / 2, w, h), self.art, QRectF(self.art.rect()))
        shade = QLinearGradient(0, H - 190, 0, H)
        shade.setColorAt(0, QColor(18, 12, 38, 0))
        shade.setColorAt(1, QColor(18, 12, 38, 215))
        p.fillRect(card, shade)

        white = QColor(255, 255, 255)
        soft = QColor(255, 255, 255, 190)
        title = QFont(self.title_font, 34, QFont.Light)
        title.setLetterSpacing(QFont.AbsoluteSpacing, 8)
        p.setFont(title)
        p.setPen(white)
        p.drawText(QPointF(36, H - 74), "AFK")

        small = QFont(self.text_font, 10)
        small.setLetterSpacing(QFont.AbsoluteSpacing, .6)
        p.setFont(small)
        p.setPen(QPen(white, 1.6, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(QRectF(38, H - 59, 12, 12), int(-t * 320 % 360 * 16), 250 * 16)
        p.setPen(soft)
        p.drawText(QPointF(60, H - 49), self.status)
        p.drawText(QRectF(W - 136, H - 62, 100, 18), Qt.AlignRight, f"{round(self.progress * 100)}%")

        bar = QRectF(36, H - 33, W - 72, 3)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 55))
        p.drawRoundedRect(bar, 1.5, 1.5)
        fill = QRectF(bar.left(), bar.top(), bar.width() * self.progress, bar.height())
        p.setBrush(white)
        p.drawRoundedRect(fill, 1.5, 1.5)
        p.setBrush(QColor(255, 255, 255, 60))
        p.drawEllipse(QPointF(fill.right(), bar.center().y()), 7, 7)
        p.setBrush(white)
        p.drawEllipse(QPointF(fill.right(), bar.center().y()), 3, 3)
        p.end()


class UpdateThread(QThread):
    done = Signal(str, str)
    def run(self):
        try:
            status, msg = updater.check_and_update()
        except Exception as e:
            status, msg = "error", str(e)
        self.done.emit(status, msg)


def run_splash_and_update():
    app = QApplication.instance() or QApplication(sys.argv)
    splash = SplashWidget()
    screen = app.primaryScreen().geometry()
    splash.move(screen.center() - splash.rect().center())
    splash.show()

    updater_thread = UpdateThread()

    def start_gui():
        # модули ещё не импортированы, поэтому свежие файлы из updates/ подхватятся без перезапуска
        try:
            import gui
            gui.show_main_window()
            splash.fade_out()   # закрываем ПОСЛЕ показа главного окна, иначе Qt решит, что окон нет, и выйдет
        except Exception:
            import traceback
            error_msg = traceback.format_exc()
            print(error_msg)
            splash.hide()
            from PySide6.QtWidgets import QMessageBox
            box = QMessageBox()
            box.setWindowTitle("Ошибка")
            box.setText("Не удалось запустить интерфейс! Удалите папку updates рядом с exe и попробуйте снова.")
            box.setDetailedText(error_msg)
            box.exec()
            app.quit()

    def on_update_finished(status, msg):
        QTimer.singleShot(700, lambda: splash.finish(msg, start_gui))  # дать насладиться анимацией :)

    updater_thread.done.connect(on_update_finished)
    updater_thread.start()
    app.exec()
