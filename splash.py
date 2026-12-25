import math
import os
import random
import sys

from PySide6.QtCore import Qt, QThread, Signal, QTimer, QRectF, QPointF, QElapsedTimer
from PySide6.QtGui import (QPainter, QColor, QPen, QBrush, QLinearGradient, QRadialGradient,
                           QConicalGradient, QPainterPath, QFont, QPixmap)
from PySide6.QtWidgets import QApplication, QWidget

import updater

ACCENT = QColor("#7B2CBF")
ACCENT2 = QColor("#C77DFF")
W, H, M, RADIUS = 800, 450, 24, 28
BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def alpha(color, a):
    c = QColor(color)
    c.setAlpha(max(0, min(255, int(a))))
    return c


class SplashWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.SplashScreen)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(W + 2 * M, H + 2 * M)
        self.art = QPixmap(os.path.join(BASE, "assets", "splash.jpg"))
        self.clock = QElapsedTimer()
        self.clock.start()
        self.particles = [(random.random(), random.random(), random.uniform(.02, .08),
                           random.uniform(1, 3), random.uniform(0, 6)) for _ in range(40)]
        self.status = "Проверка обновлений"
        self.progress = None
        self.target_progress = None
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
        self.progress = 0.0 if self.progress is None else self.progress
        self.target_progress = 1.0
        QTimer.singleShot(1400, callback)

    def fade_out(self, callback=None):
        self.fading_out = True
        self.on_faded = callback

    def _tick(self):
        self.opacity = max(0.0, self.opacity - .06) if self.fading_out else min(1.0, self.opacity + .05)
        self.setWindowOpacity(self.opacity)
        if self.fading_out and self.opacity == 0.0:
            self.timer.stop()
            self.close()
            if self.on_faded:
                self.on_faded()
            return
        if self.target_progress is not None:
            self.progress += (self.target_progress - self.progress) * .06
        self.update()

    def paintEvent(self, event):
        t = self.clock.elapsed() / 1000.0
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        card = QRectF(M, M, W, H)
        p.setPen(Qt.NoPen)
        for i in range(M, 0, -3):
            p.setBrush(alpha(ACCENT, 34 * (1 - i / M) ** 2))
            p.drawRoundedRect(card.adjusted(-i, -i, i, i), RADIUS + i, RADIUS + i)

        path = QPainterPath()
        path.addRoundedRect(card, RADIUS, RADIUS)
        p.save()
        p.setClipPath(path)
        p.fillRect(card, QColor("#160E26"))
        if not self.art.isNull():
            zoom = 1.02 + .02 * math.sin(t * .6)          # картинка медленно «дышит»
            w, h = W * zoom, H * zoom
            p.drawPixmap(QRectF(M - (w - W) / 2, M - (h - H) / 2, w, h), self.art, QRectF(self.art.rect()))
        shade = QLinearGradient(0, card.bottom() - 200, 0, card.bottom())
        shade.setColorAt(0, QColor(16, 8, 34, 0))
        shade.setColorAt(1, QColor(16, 8, 34, 225))
        p.fillRect(card, shade)

        for px, py, speed, r, phase in self.particles:     # светящиеся частицы
            x = card.left() + (px * W + math.sin(t + phase) * 14)
            y = card.top() + ((py - t * speed) % 1.0) * H
            a = 120 + 110 * math.sin(t * 2.4 + phase)
            p.setBrush(alpha(ACCENT2, a * .25))
            p.drawEllipse(QPointF(x, y), r * 3, r * 3)
            p.setBrush(QColor(255, 255, 255, max(0, int(a))))
            p.drawEllipse(QPointF(x, y), r * .7, r * .7)
        p.restore()

        left = card.left() + 34
        center = QPointF(left + 28, card.bottom() - 112)   # крутящиеся кольца
        core = QRadialGradient(center, 30)
        core.setColorAt(0, alpha(ACCENT2, 220))
        core.setColorAt(1, alpha(ACCENT, 0))
        p.setBrush(core)
        p.drawEllipse(center, 30, 30)
        p.setBrush(Qt.NoBrush)
        for radius, speed, span, width in ((14, 260, 110, 3), (21, -180, 150, 2.4), (28, 110, 70, 2)):
            pen = QPen(QColor(255, 255, 255, 230) if radius == 14 else ACCENT2, width)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            ring = QRectF(center.x() - radius, center.y() - radius, radius * 2, radius * 2)
            start = (t * speed) % 360
            p.drawArc(ring, int(start * 16), span * 16)
            p.drawArc(ring, int((start + 180) * 16), span * 8)

        p.setPen(QColor(255, 255, 255))
        p.setFont(QFont("Segoe UI", 28, QFont.Bold))
        p.drawText(QRectF(left + 70, center.y() - 34, 300, 44), Qt.AlignLeft | Qt.AlignVCenter, "AFK")
        p.setFont(QFont("Segoe UI", 10))
        p.setPen(QColor(225, 212, 250))
        dots = "." * (int(t * 2.5) % 4) if self.target_progress is None else ""
        p.drawText(QRectF(left + 72, center.y() + 8, 330, 22), Qt.AlignLeft, self.status + dots)

        bar = QRectF(left, card.bottom() - 52, 390, 12)    # ползунок
        p.setPen(QPen(alpha(ACCENT2, 110), 1))
        p.setBrush(QColor(20, 10, 40, 190))
        p.drawRoundedRect(bar, 6, 6)
        if self.progress is None:
            seg = bar.width() * .3
            x = bar.left() + (t * .7 % 1.0) * (bar.width() + seg) - seg
            fill = QRectF(max(bar.left(), x), bar.top(), 0, bar.height())
            fill.setRight(min(bar.right(), x + seg))
        else:
            fill = QRectF(bar.left(), bar.top(), max(12, bar.width() * self.progress), bar.height())
        if fill.width() > 0:
            grad = QLinearGradient(bar.topLeft(), bar.topRight())
            grad.setColorAt(0, ACCENT)
            grad.setColorAt(1, ACCENT2)
            p.setPen(Qt.NoPen)
            p.setBrush(grad)
            p.drawRoundedRect(fill, 6, 6)
            shine_x = fill.left() + (t * 180) % (fill.width() + 60) - 30
            shine = QLinearGradient(shine_x - 24, 0, shine_x + 24, 0)
            shine.setColorAt(0, QColor(255, 255, 255, 0))
            shine.setColorAt(.5, QColor(255, 255, 255, 150))
            shine.setColorAt(1, QColor(255, 255, 255, 0))
            p.setBrush(shine)
            p.drawRoundedRect(fill, 6, 6)
            knob = QPointF(fill.right(), bar.center().y())
            p.setBrush(alpha(ACCENT2, 90))
            p.drawEllipse(knob, 12 + 2 * math.sin(t * 5), 12 + 2 * math.sin(t * 5))
            p.setBrush(QColor(255, 255, 255))
            p.drawEllipse(knob, 5, 5)
        if self.progress is not None:
            p.setPen(QColor(255, 255, 255))
            p.drawText(QRectF(bar.right() + 16, bar.top() - 5, 60, 22), Qt.AlignLeft, f"{round(self.progress * 100)}%")

        border = QConicalGradient(card.center(), (-t * 100) % 360)
        for pos, color in ((0, ACCENT2), (.2, alpha(ACCENT, 60)), (.8, alpha(ACCENT, 60)), (1, ACCENT2)):
            border.setColorAt(pos, color)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QBrush(border), 2))
        p.drawRoundedRect(card.adjusted(1, 1, -1, -1), RADIUS - 1, RADIUS - 1)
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
