import math
import random
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (QBrush, QColor, QFont, QGuiApplication, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPolygonF, QRadialGradient)
from PySide6.QtWidgets import QApplication, QWidget

W, H = 760, 440


class BaseSplash(QWidget):
    title = "AFK"
    subtitle = "Тени Пика  •  авто-ферма"
    accent = (255, 80, 60)

    def __init__(self, auto_ms=3200):
        super().__init__(None, Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(W, H)
        g = QGuiApplication.primaryScreen().availableGeometry()
        self.move(g.center().x() - W // 2, g.center().y() - H // 2)
        self.t0 = time.perf_counter()
        self.last = self.t0
        self.progress = 0.0
        self.target = 0.0
        self.manual = False
        self.auto_ms = auto_ms
        self.auto_close = False
        self.status = "Загрузка…"
        self.closing = False
        self.alpha = 0.0
        self.setWindowOpacity(0.0)
        self.setup()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)

    def setup(self):
        pass

    @property
    def t(self):
        return time.perf_counter() - self.t0

    def set_progress(self, value, text=None):
        self.manual = True
        self.target = max(0.0, min(1.0, value))
        if text:
            self.status = text

    def finish(self, widget=None):
        self.closing = True
        self._widget = widget

    def _tick(self):
        now = time.perf_counter()
        dt, self.last = now - self.last, now
        if not self.manual:
            self.target = min(1.0, self.t * 1000 / self.auto_ms)
            if self.target > 0.3:
                self.status = "Подключение модулей…"
            if self.target > 0.7:
                self.status = "Почти готово…"
        self.progress += (self.target - self.progress) * min(1.0, dt * 6)
        if self.auto_close and self.progress > 0.995:
            self.closing = True
        self.alpha += (-1 if self.closing else 1) * dt * 3.0
        self.alpha = max(0.0, min(1.0, self.alpha))
        self.setWindowOpacity(self.alpha)
        if self.closing and self.alpha <= 0:
            self.timer.stop()
            self.close()
            w = getattr(self, "_widget", None)
            if w is not None:
                w.show()
                w.raise_()
            if self.auto_close:
                QApplication.quit()
            return
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(10, 10, W - 20, H - 20)
        path = QPainterPath()
        path.addRoundedRect(r, 24, 24)
        p.setClipPath(path)
        self.draw_bg(p, r)
        self.draw_ui(p)
        p.setClipping(False)
        p.setPen(QPen(QColor(*self.accent, 150), 2))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(r, 24, 24)

    def draw_bg(self, p, r):
        pass

    def draw_ui(self, p):
        p.setFont(QFont("Segoe UI", 34, QFont.Bold))
        tr = QRectF(0, 262, W, 60)
        for k, a in ((7, 22), (4, 40), (2, 70)):
            p.setPen(QColor(*self.accent, a))
            for dx, dy in ((-k, 0), (k, 0), (0, -k), (0, k)):
                p.drawText(tr.translated(dx, dy), Qt.AlignCenter, self.title)
        p.setPen(QColor(255, 255, 255))
        p.drawText(tr, Qt.AlignCenter, self.title)
        p.setFont(QFont("Segoe UI", 12))
        p.setPen(QColor(225, 225, 240, 210))
        p.drawText(QRectF(0, 322, W, 28), Qt.AlignCenter, self.subtitle)
        x0, y0, w, h = 90, 378, W - 180, 8
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 40))
        p.drawRoundedRect(QRectF(x0, y0, w, h), 4, 4)
        fw = max(h, w * self.progress)
        g = QLinearGradient(x0, 0, x0 + fw, 0)
        g.setColorAt(0, QColor(*self.accent))
        g.setColorAt(1, QColor(255, 255, 255))
        p.setBrush(QBrush(g))
        p.drawRoundedRect(QRectF(x0, y0, fw, h), 4, 4)
        sx = x0 + (self.t * 260) % (fw + 60) - 30
        sg = QLinearGradient(sx - 25, 0, sx + 25, 0)
        sg.setColorAt(0, QColor(255, 255, 255, 0))
        sg.setColorAt(.5, QColor(255, 255, 255, 140))
        sg.setColorAt(1, QColor(255, 255, 255, 0))
        p.setClipRect(QRectF(x0, y0, fw, h))
        p.setBrush(QBrush(sg))
        p.drawRect(QRectF(sx - 25, y0, 50, h))
        p.setClipping(False)
        p.setFont(QFont("Segoe UI", 9))
        p.setPen(QColor(230, 230, 240, 190))
        p.drawText(QRectF(x0, 392, w, 20), Qt.AlignLeft, self.status)
        p.drawText(QRectF(x0, 392, w, 20), Qt.AlignRight, f"{int(self.progress * 100)}%")


def shuriken_path(R, inner=0.3):
    pts = []
    for i in range(8):
        a = math.radians(i * 45 - 90)
        rad = R if i % 2 == 0 else R * inner
        pts.append(QPointF(math.cos(a) * rad, math.sin(a) * rad))
    path = QPainterPath()
    path.addPolygon(QPolygonF(pts))
    path.closeSubpath()
    hole = QPainterPath()
    hole.addEllipse(QPointF(0, 0), R * 0.12, R * 0.12)
    return path.subtracted(hole)


class SharinganSplash(BaseSplash):
    accent = (255, 60, 60)

    def setup(self):
        self.embers = [(random.uniform(0, W), random.uniform(0, H), random.uniform(15, 60),
                        random.uniform(.5, 2), random.uniform(0, 6), random.uniform(1, 3))
                       for _ in range(70)]
        self.tomoe = QPainterPath()
        self.tomoe.moveTo(-14, -5)
        self.tomoe.cubicTo(-30, -12, -34, -32, -18, -44)
        self.tomoe.cubicTo(-26, -30, -14, -20, 8, -12)
        self.tomoe.closeSubpath()

    def draw_bg(self, p, r):
        g = QRadialGradient(W / 2, 185, 430)
        g.setColorAt(0, QColor(130, 12, 24))
        g.setColorAt(.5, QColor(42, 6, 16))
        g.setColorAt(1, QColor(6, 4, 10))
        p.fillRect(r, QBrush(g))
        p.setPen(Qt.NoPen)
        for ex, ey, sp, fr, ph, sz in self.embers:
            x = (ex + math.sin(self.t * fr + ph) * 18) % W
            y = (ey - self.t * sp) % H
            a = int(max(20, min(255, 130 + 120 * math.sin(self.t * 3 + ph))))
            p.setBrush(QColor(255, 130, 50, a))
            p.drawEllipse(QPointF(x, y), sz, sz)
        cx, cy = W / 2, 165
        pulse = 1 + 0.04 * math.sin(self.t * 3)
        glow = QRadialGradient(cx, cy, 170)
        glow.setColorAt(0, QColor(255, 40, 40, 150))
        glow.setColorAt(1, QColor(255, 40, 40, 0))
        p.setBrush(QBrush(glow))
        p.drawEllipse(QPointF(cx, cy), 170, 170)
        p.save()
        p.translate(cx, cy)
        p.scale(pulse, pulse)
        eye = QRadialGradient(0, 0, 95)
        eye.setColorAt(0, QColor(255, 70, 60))
        eye.setColorAt(1, QColor(150, 8, 16))
        p.setBrush(QBrush(eye))
        p.setPen(QPen(QColor(15, 0, 0), 4))
        p.drawEllipse(QPointF(0, 0), 95, 95)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(15, 0, 0), 3))
        p.drawEllipse(QPointF(0, 0), 62, 62)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(10, 0, 0))
        p.drawEllipse(QPointF(0, 0), 17, 17)
        for k in range(3):
            p.save()
            p.rotate(self.t * 70 + k * 120)
            p.translate(0, -62)
            p.drawEllipse(QPointF(0, 0), 15, 15)
            p.drawPath(self.tomoe)
            p.restore()
        p.restore()


class MatrixSplash(BaseSplash):
    accent = (60, 255, 190)
    CH = "影火水風雷土忍術木葉暁尾獣九喇嘛螺旋丸千鳥写輪眼術印封"

    def setup(self):
        self.cols = [[x, random.uniform(0, H), random.uniform(60, 190),
                      [random.choice(self.CH) for _ in range(22)]] for x in range(14, W, 22)]

    def draw_bg(self, p, r):
        g = QLinearGradient(0, 0, 0, H)
        g.setColorAt(0, QColor(2, 14, 14))
        g.setColorAt(1, QColor(0, 6, 10))
        p.fillRect(r, QBrush(g))
        p.setFont(QFont("Yu Gothic", 13, QFont.Bold))
        for col in self.cols:
            x, y0, sp, chars = col
            head = (y0 + self.t * sp) % (H + 22 * 16)
            if random.random() < .05:
                chars[random.randrange(len(chars))] = random.choice(self.CH)
            for i, ch in enumerate(chars):
                y = head - i * 16
                if y < -16 or y > H + 16:
                    continue
                a = max(0, 255 - i * 12)
                c = QColor(230, 255, 245, a) if i == 0 else QColor(40, 255, 170, a)
                p.setPen(c)
                p.drawText(QPointF(x, y), ch)
        v = QRadialGradient(W / 2, H / 2, 380)
        v.setColorAt(0, QColor(0, 0, 0, 0))
        v.setColorAt(1, QColor(0, 0, 0, 190))
        p.fillRect(r, QBrush(v))


class SakuraSplash(BaseSplash):
    accent = (255, 150, 200)

    def setup(self):
        self.petals = [[random.uniform(0, W), random.uniform(0, H), random.uniform(25, 70),
                        random.uniform(.5, 2), random.uniform(0, 6), random.uniform(5, 11),
                        random.uniform(0, 360), random.uniform(-120, 120)] for _ in range(60)]

    def mountains(self, p, base, amp, speed, color):
        path = QPainterPath()
        path.moveTo(-10, H)
        for x in range(-10, W + 20, 10):
            y = base + amp * math.sin((x + self.t * speed) / 90) + amp * .5 * math.sin((x + self.t * speed) / 37)
            path.lineTo(x, y)
        path.lineTo(W + 10, H)
        p.fillPath(path, color)

    def draw_bg(self, p, r):
        g = QLinearGradient(0, 0, 0, H)
        g.setColorAt(0, QColor(40, 20, 90))
        g.setColorAt(.55, QColor(210, 90, 130))
        g.setColorAt(1, QColor(255, 170, 110))
        p.fillRect(r, QBrush(g))
        mg = QRadialGradient(W * .72, 120, 130)
        mg.setColorAt(0, QColor(255, 245, 220, 255))
        mg.setColorAt(.35, QColor(255, 230, 200, 230))
        mg.setColorAt(1, QColor(255, 200, 200, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(mg))
        p.drawEllipse(QPointF(W * .72, 120), 130, 130)
        self.mountains(p, 300, 18, 6, QColor(110, 50, 110, 200))
        self.mountains(p, 345, 22, 12, QColor(70, 30, 80, 230))
        self.mountains(p, 395, 16, 20, QColor(30, 14, 44, 255))
        for pt in self.petals:
            x = (pt[0] + math.sin(self.t * pt[3] + pt[4]) * 30) % W
            y = (pt[1] + self.t * pt[2]) % (H + 20) - 10
            p.save()
            p.translate(x, y)
            p.rotate(pt[6] + self.t * pt[7])
            p.setBrush(QColor(255, 190, 215, 215))
            p.drawEllipse(QPointF(0, 0), pt[5], pt[5] * .55)
            p.restore()


class ShurikenSplash(BaseSplash):
    accent = (255, 60, 220)

    def setup(self):
        self.big = shuriken_path(88)
        self.small = shuriken_path(16)
        self.flyers = [[random.uniform(0, W), random.uniform(40, 230), random.uniform(120, 320)]
                       for _ in range(9)]

    def draw_bg(self, p, r):
        g = QLinearGradient(0, 0, 0, H)
        g.setColorAt(0, QColor(10, 4, 40))
        g.setColorAt(.58, QColor(90, 10, 90))
        g.setColorAt(1, QColor(8, 4, 30))
        p.fillRect(r, QBrush(g))
        hy = 245
        sun = QRadialGradient(W / 2, hy, 160)
        sun.setColorAt(0, QColor(255, 190, 60, 220))
        sun.setColorAt(.6, QColor(255, 60, 150, 120))
        sun.setColorAt(1, QColor(255, 60, 150, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(sun))
        p.drawEllipse(QPointF(W / 2, hy), 160, 160)
        p.setPen(QPen(QColor(255, 60, 220, 160), 1.2))
        n = 9
        for i in range(n):
            f = ((i + (self.t * .6) % 1) / n) ** 2
            y = hy + (H - hy) * f
            p.drawLine(QPointF(0, y), QPointF(W, y))
        for i in range(-12, 13):
            p.drawLine(QPointF(W / 2, hy), QPointF(W / 2 + i * 90, H))
        for fl in self.flyers:
            x = (fl[0] + self.t * fl[2]) % (W + 80) - 40
            p.save()
            p.translate(x, fl[1])
            p.rotate(self.t * 700)
            p.setBrush(QColor(120, 240, 255, 230))
            p.setPen(Qt.NoPen)
            p.drawPath(self.small)
            p.restore()
            for k in range(1, 6):
                p.setBrush(QColor(120, 240, 255, 50 - k * 8))
                p.drawEllipse(QPointF(x - k * 14, fl[1]), 3, 3)
        cx, cy = W / 2, 150
        gl = QRadialGradient(cx, cy, 130)
        gl.setColorAt(0, QColor(255, 60, 220, 120))
        gl.setColorAt(1, QColor(255, 60, 220, 0))
        p.setBrush(QBrush(gl))
        p.drawEllipse(QPointF(cx, cy), 130, 130)
        p.save()
        p.translate(cx, cy)
        p.rotate(self.t * 160)
        sg = QLinearGradient(-88, -88, 88, 88)
        sg.setColorAt(0, QColor(230, 240, 255))
        sg.setColorAt(1, QColor(120, 130, 170))
        p.setBrush(QBrush(sg))
        p.setPen(QPen(QColor(255, 60, 220), 2))
        p.drawPath(self.big)
        p.restore()


STYLES = {"sharingan": SharinganSplash, "matrix": MatrixSplash,
          "sakura": SakuraSplash, "shuriken": ShurikenSplash}


def create_splash(style="random", auto_ms=3200):
    cls = random.choice(list(STYLES.values())) if style not in STYLES else STYLES[style]
    return cls(auto_ms)


def run_splash(style="random", auto_ms=3200):
    s = create_splash(style, auto_ms)
    s.show()
    QApplication.processEvents()
    return s
