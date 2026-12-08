import math
import random
import sys

from PySide6.QtCore import Qt, QThread, Signal, QTimer, QRectF, QPointF, QElapsedTimer
from PySide6.QtGui import (QPainter, QColor, QPen, QBrush, QLinearGradient, QRadialGradient,
                           QConicalGradient, QPainterPath, QFont)
from PySide6.QtWidgets import QApplication, QWidget

import updater

ACCENT = QColor("#7B2CBF")
ACCENT2 = QColor("#C77DFF")
BG_TOP = QColor("#160E26")
BG_BOT = QColor("#0B0914")

W, H, M = 560, 320, 28          # размер карточки и поля под тень
RADIUS = 24


class Particle:
    def __init__(self, w, h, fresh=False):
        self.x = random.uniform(0, w)
        self.y = random.uniform(0, h) if fresh else h + 5
        self.r = random.uniform(0.8, 2.2)
        self.vy = random.uniform(0.15, 0.55)
        self.vx = random.uniform(-0.12, 0.12)
        self.a = random.uniform(0.15, 0.6)


class SplashWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.SplashScreen)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(W + 2 * M, H + 2 * M)

        self.clock = QElapsedTimer(); self.clock.start()
        self.particles = [Particle(W, H, fresh=True) for _ in range(45)]
        self.status = "Проверка обновлений"
        self.status_alpha = 1.0
        self.progress = None        # None = бесконечная загрузка, иначе 0..1
        self.target_progress = None
        self.opacity = 0.0
        self.fading_out = False
        self.on_faded = None

        self.timer = QTimer(self); self.timer.timeout.connect(self._tick); self.timer.start(16)

    # ─── API ───
    def set_status(self, text):
        self.status = text; self.status_alpha = 0.0

    def finish(self, text, callback):
        """Довести полосу до 100% и вызвать callback."""
        self.set_status(text)
        self.progress = 0.0 if self.progress is None else self.progress
        self.target_progress = 1.0
        QTimer.singleShot(900, callback)

    def fade_out(self, callback=None):
        self.fading_out = True; self.on_faded = callback

    # ─── анимация ───
    def _tick(self):
        if self.fading_out:
            self.opacity = max(0.0, self.opacity - 0.06)
            if self.opacity == 0.0:
                self.timer.stop(); self.close()
                if self.on_faded: self.on_faded()
                return
        else:
            self.opacity = min(1.0, self.opacity + 0.05)
        self.setWindowOpacity(self.opacity)

        self.status_alpha = min(1.0, self.status_alpha + 0.06)
        if self.target_progress is not None:
            self.progress += (self.target_progress - self.progress) * 0.12

        for p in self.particles:
            p.y -= p.vy; p.x += p.vx
            if p.y < -5:
                p.__init__(W, H)
        self.update()

    def paintEvent(self, e):
        t = self.clock.elapsed() / 1000.0
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        card = QRectF(M, M, W, H)

        # мягкая тень + свечение
        for i in range(M, 0, -2):
            a = int(55 * (1 - i / M) ** 2)
            glow = QColor(ACCENT); glow.setAlpha(a // 2)
            p.setPen(Qt.NoPen); p.setBrush(glow)
            p.drawRoundedRect(card.adjusted(-i, -i, i, i), RADIUS + i, RADIUS + i)

        # фон карточки
        path = QPainterPath(); path.addRoundedRect(card, RADIUS, RADIUS)
        bg = QLinearGradient(card.topLeft(), card.bottomLeft())
        bg.setColorAt(0, BG_TOP); bg.setColorAt(1, BG_BOT)
        p.fillPath(path, bg)

        p.save(); p.setClipPath(path)
        # большое размытое пятно, которое медленно плавает
        cx = card.center().x() + math.sin(t * 0.6) * 120
        cy = card.top() + 80 + math.cos(t * 0.45) * 40
        blob = QRadialGradient(QPointF(cx, cy), 260)
        c1 = QColor(ACCENT); c1.setAlpha(70); blob.setColorAt(0, c1)
        blob.setColorAt(1, QColor(0, 0, 0, 0))
        p.fillRect(card, blob)
        # частицы
        p.setPen(Qt.NoPen)
        for pt in self.particles:
            c = QColor(ACCENT2); c.setAlphaF(pt.a * (0.6 + 0.4 * math.sin(t * 2 + pt.x)))
            p.setBrush(c); p.drawEllipse(QPointF(card.left() + pt.x, card.top() + pt.y), pt.r, pt.r)
        p.restore()

        # бегущая градиентная рамка
        cg = QConicalGradient(card.center(), (-t * 120) % 360)
        cg.setColorAt(0.00, ACCENT2)
        cg.setColorAt(0.15, ACCENT)
        cg.setColorAt(0.40, QColor(123, 44, 191, 40))
        cg.setColorAt(0.60, QColor(123, 44, 191, 40))
        cg.setColorAt(0.85, ACCENT)
        cg.setColorAt(1.00, ACCENT2)
        p.setBrush(Qt.NoBrush); p.setPen(QPen(QBrush(cg), 2.0))
        p.drawRoundedRect(card.adjusted(1, 1, -1, -1), RADIUS - 1, RADIUS - 1)

        # центральный спиннер: ядро + три кольца-дуги
        center = QPointF(card.center().x(), card.top() + 125)
        pulse = 0.5 + 0.5 * math.sin(t * 3)
        core = QRadialGradient(center, 34 + 6 * pulse)
        cc = QColor(ACCENT2); cc.setAlpha(200); core.setColorAt(0, cc)
        cm = QColor(ACCENT); cm.setAlpha(90); core.setColorAt(0.5, cm)
        core.setColorAt(1, QColor(0, 0, 0, 0))
        p.setPen(Qt.NoPen); p.setBrush(core); p.drawEllipse(center, 40, 40)
        p.setBrush(QColor(255, 255, 255, 230)); p.drawEllipse(center, 4 + 1.5 * pulse, 4 + 1.5 * pulse)

        for i, (rad, speed, span, width) in enumerate([(30, 200, 100, 3.0), (44, -140, 140, 2.0), (58, 90, 60, 1.5)]):
            col = QColor(ACCENT2 if i == 0 else ACCENT); col.setAlpha(230 - i * 50)
            pen = QPen(col, width); pen.setCapStyle(Qt.RoundCap); p.setPen(pen); p.setBrush(Qt.NoBrush)
            r = QRectF(center.x() - rad, center.y() - rad, rad * 2, rad * 2)
            start = (t * speed + i * 120) % 360
            p.drawArc(r, int(start * 16), int(span * 16))
            p.drawArc(r, int((start + 180) * 16), int(span * 0.4 * 16))

        # орбитальные точки
        for k in range(3):
            ang = t * 1.6 + k * 2 * math.pi / 3
            ox = center.x() + math.cos(ang) * 72; oy = center.y() + math.sin(ang) * 72 * 0.35
            d = QColor(ACCENT2); d.setAlpha(180); p.setPen(Qt.NoPen); p.setBrush(d)
            p.drawEllipse(QPointF(ox, oy), 2.5, 2.5)

        # статус
        dots = "." * (int(t * 2.5) % 4) if self.target_progress is None else ""
        f = QFont("Segoe UI", 11); f.setLetterSpacing(QFont.AbsoluteSpacing, 0.6); p.setFont(f)
        sc = QColor(220, 210, 240); sc.setAlphaF(0.85 * self.status_alpha); p.setPen(sc)
        p.drawText(QRectF(card.left(), card.bottom() - 92, W, 24), Qt.AlignCenter, self.status + dots)

        # полоса загрузки
        bar = QRectF(card.left() + 70, card.bottom() - 52, W - 140, 6)
        p.setPen(Qt.NoPen); p.setBrush(QColor(255, 255, 255, 18)); p.drawRoundedRect(bar, 3, 3)
        lg = QLinearGradient(bar.topLeft(), bar.topRight())
        lg.setColorAt(0, ACCENT); lg.setColorAt(1, ACCENT2); p.setBrush(lg)
        if self.progress is None:
            seg = bar.width() * 0.28
            x = bar.left() + ((t * 0.7) % 1.0) * (bar.width() + seg) - seg
            fill = QRectF(max(bar.left(), x), bar.top(), 0, bar.height())
            fill.setRight(min(bar.right(), x + seg))
            if fill.width() > 0: p.drawRoundedRect(fill, 3, 3)
        else:
            fill = QRectF(bar.left(), bar.top(), bar.width() * self.progress, bar.height())
            p.drawRoundedRect(fill, 3, 3)
            gl = QColor(ACCENT2); gl.setAlpha(120); p.setBrush(gl)
            p.drawEllipse(QPointF(fill.right(), bar.center().y()), 6, 6)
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
