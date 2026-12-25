import json
import os
import random
import time

from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QTabWidget, QColorDialog, QFileDialog, QLineEdit
import re
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QLineEdit, QSpinBox, QComboBox, QCheckBox, QAbstractSpinBox,
    QDialog, QFormLayout, QMessageBox, QFrame, QScrollArea, QTextEdit, QStackedWidget,
    QGraphicsOpacityEffect, QGraphicsDropShadowEffect, QSizePolicy, QLayout
)
from PySide6.QtCore import QSize, Qt, QTimer, QThread, Signal, QPointF, QRectF, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import (QPainter, QColor, QBrush, QPen, QKeySequence, QShortcut,
                           QLinearGradient, QFont)

from accounts import load_accounts, add_account, remove_account, update_account
import bluestacks
import config
import farming

# ═══════════════════════════════ ТЕМЫ ═══════════════════════════════

THEMES = {
    "violet":  dict(name="Фиолетовый вайб", bg="#0B0914", surface="#130E1F", surface2="#1B1430", border="#2A1F45",
                    accent="#7B2CBF", accent2="#C77DFF", text="#EDE7F6", muted="#8A7FA3", on_accent="#FFFFFF"),
    "neon":    dict(name="Неон", bg="#060A12", surface="#0C1320", surface2="#121D30", border="#1C2F4A",
                    accent="#0096C7", accent2="#48E5FF", text="#E3F4FF", muted="#6F8BA6", on_accent="#FFFFFF"),
    "sunset":  dict(name="Закат", bg="#110A0C", surface="#1B1014", surface2="#26161C", border="#3A2129",
                    accent="#E63E5C", accent2="#FF9F68", text="#FFEDE8", muted="#A57F86", on_accent="#FFFFFF"),
    "emerald": dict(name="Изумруд", bg="#06100C", surface="#0C1913", surface2="#12241B", border="#1D3A2B",
                    accent="#0E9F6E", accent2="#6EE7B7", text="#E6FFF5", muted="#74A08D", on_accent="#FFFFFF"),
    "gold":    dict(name="Золото", bg="#0E0C08", surface="#17140D", surface2="#211C12", border="#382F1D",
                    accent="#C8901A", accent2="#F5D060", text="#FFF7E3", muted="#A39572", on_accent="#1A1406"),
    "crimson": dict(name="Кровь", bg="#0D0707", surface="#170C0C", surface2="#221111", border="#3B1A1A",
                    accent="#B91C1C", accent2="#F87171", text="#FFEAEA", muted="#A27A7A", on_accent="#FFFFFF"),
    "graphite": dict(name="Графит", bg="#0B0B0D", surface="#141417", surface2="#1C1C21", border="#2B2B33",
                    accent="#9CA3AF", accent2="#F4F4F5", text="#F4F4F5", muted="#7C7C86", on_accent="#0B0B0D"),
    "ice":     dict(name="Лёд (светлая)", bg="#EEF2F9", surface="#FFFFFF", surface2="#F3F6FC", border="#DCE3EF",
                    accent="#4F6BED", accent2="#8EA2FF", text="#18203A", muted="#6A7591", on_accent="#FFFFFF", hi="#4F6BED"),
}
OK, ERR, WARN = "#4ADE80", "#F87171", "#FBBF24"

def _mix(color, k, base=(8, 8, 12)):
    return "#" + "".join(f"{int(b + (int(color[i:i+2], 16) - b) * k):02X}" for i, b in zip((1, 3, 5), base))


for _i, (_n, _a, _b) in enumerate([('Океан', '#1D6FD8', '#6CB6FF'), ('Сакура', '#D6457F', '#FF9EC4'), ('Лайм', '#65A30D', '#BEF264'), ('Мята', '#0D9488', '#5EEAD4'), ('Лава', '#EA580C', '#FDBA74'), ('Индиго', '#4F46E5', '#A5B4FC'), ('Фуксия', '#C026D3', '#F0ABFC'), ('Лёд', '#0284C7', '#BAE6FD'), ('Янтарь', '#B45309', '#FCD34D'), ('Токсик', '#16A34A', '#D9F99D'), ('Вино', '#9F1239', '#FDA4AF'), ('Полночь', '#1E40AF', '#93C5FD'), ('Медь', '#9A3412', '#FB923C'), ('Аврора', '#0F766E', '#C4B5FD'), ('Киберпанк', '#DB2777', '#22D3EE'), ('Чакра', '#2563EB', '#34D399'), ('Шаринган', '#991B1B', '#EF4444')]):
    THEMES[f"x{_i}"] = dict(name=_n, bg=_mix(_a, .04), surface=_mix(_a, .09), surface2=_mix(_a, .15), border=_mix(_a, .28),
                            accent=_a, accent2=_b, text="#F3F4F8", muted=_mix(_b, .55), on_accent="#FFFFFF")

SETTINGS_FILE = os.path.join(config.BASE_DIR, "settings.json")


def load_settings():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_settings(s):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


SETTINGS = load_settings()


def _blend(a, b, t):
    return "#" + "".join(f"{int(int(a[i:i+2], 16) * (1 - t) + int(b[i:i+2], 16) * t):02X}" for i in (1, 3, 5))


def make_theme(name, accent, accent2, base):
    return dict(name=name, bg=base, surface=_blend(base, accent, .08), surface2=_blend(base, accent, .14),
                border=_blend(base, accent, .3), accent=accent, accent2=accent2, text="#F3F4F8",
                muted=_blend(accent2, base, .45), on_accent="#FFFFFF")


for _i, (_n, _a, _b) in enumerate([('Акацуки', '#C81E1E', '#FCA5A5'), ('Хокаге', '#F97316', '#FED7AA'), ('Сусаноо', '#3B82F6', '#BFDBFE'), ('Куноичи', '#EC4899', '#FBCFE8'), ('Анбу', '#64748B', '#CBD5E1'), ('Лес', '#15803D', '#86EFAC'), ('Бордо', '#7F1D1D', '#FECACA'), ('Сумерки', '#6D28D9', '#DDD6FE'), ('Мох', '#4D7C0F', '#D9F99D'), ('Пустыня', '#A16207', '#FDE68A'), ('Неон', '#06B6D4', '#F0ABFC'), ('Закат', '#E11D48', '#FDBA74'), ('Рассвет', '#F59E0B', '#FDA4AF'), ('Графит', '#52525B', '#D4D4D8'), ('Изумруд', '#059669', '#6EE7B7'), ('Сапфир', '#1D4ED8', '#7DD3FC'), ('Золото', '#CA8A04', '#FEF08A'), ('Лаванда', '#9333EA', '#E9D5FF'), ('Кофе', '#78350F', '#FDBA74'), ('Космос', '#312E81', '#A78BFA')]):
    THEMES[f"y{_i}"] = make_theme(_n, _a, _b, _blend("#08080C", _a, .05))
CUSTOM = {"name": "Своя тема", "accent": "#8B5CF6", "accent2": "#C4B5FD", "base": "#0B0B12", **SETTINGS.get("custom_theme", {})}
THEMES["custom"] = make_theme(**CUSTOM)
CURRENT_THEME = SETTINGS.get("theme", "violet") if SETTINGS.get("theme") in THEMES else "violet"


def get_colors():
    c = dict(THEMES[CURRENT_THEME]); c.setdefault("hi", c["accent2"]); return c


def build_qss(c):
    return _base_qss(c) + f"""
    QTabWidget::pane {{ border: none; }}
    QTabBar::tab {{ background: {c['surface']}; padding: 9px 20px; margin-right: 6px; border-radius: 9px; }}
    QTabBar::tab:selected {{ background: {c['accent']}; color: {c['on_accent']}; }}
    QComboBox, QComboBox QAbstractItemView {{ background: {c['surface2']}; border: 1px solid {c['border']}; padding: 6px; }}
    """


def _base_qss(c):
    grad = f"qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {c['accent']}, stop:1 {c['accent2']})"
    return f"""
    * {{ font-family: "Segoe UI", "Inter", "Ubuntu", sans-serif; font-size: 13px; color: {c['text']}; }}
    QMainWindow, QWidget#root {{ background: {c['bg']}; }}
    QWidget#mainArea, QWidget#page, QStackedWidget {{ background: transparent; }}
    QFrame#sidebar {{ background: {c['surface']}; border-right: 1px solid {c['border']}; }}
    QLabel#section {{ color: {c['muted']}; font-size: 10px; font-weight: 700; letter-spacing: 2px; padding: 14px 6px 4px 6px; }}
    QLabel#pageTitle {{ font-size: 28px; font-weight: 800; }}
    QLabel#pageSub, QLabel#muted {{ color: {c['muted']}; }}
    QLabel#cardTitle {{ font-size: 15px; font-weight: 700; }}
    QLabel#statNum {{ font-size: 32px; font-weight: 800; color: {c['hi']}; }}
    QLabel#statCap {{ color: {c['muted']}; font-size: 12px; font-weight: 600; }}
    QLabel#bigIcon {{ font-size: 40px; color: {c['hi']}; }}

    QPushButton {{ outline: none; }}
    QPushButton#navBtn {{ background: transparent; color: {c['muted']}; text-align: left; padding: 9px 14px;
        border: none; border-radius: 10px; font-weight: 600; }}
    QPushButton#navBtn:hover {{ background: {c['surface2']}; color: {c['text']}; }}
    QPushButton#navBtn:checked {{ background: {grad}; color: {c['on_accent']}; }}
    QPushButton#primary {{ background: {grad}; color: {c['on_accent']}; border: none; border-radius: 12px;
        padding: 12px 18px; font-weight: 700; font-size: 14px; }}
    QPushButton#primary:hover {{ background: {c['accent2']}; }}
    QPushButton#primary:disabled {{ background: {c['surface2']}; color: {c['muted']}; }}
    QPushButton#ghost {{ background: {c['surface2']}; border: 1px solid {c['border']}; border-radius: 10px;
        padding: 8px 14px; font-weight: 600; }}
    QPushButton#ghost:hover {{ border-color: {c['accent']}; color: {c['hi']}; }}
    QPushButton#danger {{ background: transparent; color: {ERR}; border: 1px solid {ERR}; border-radius: 10px;
        padding: 8px 14px; font-weight: 600; }}
    QPushButton#danger:hover {{ background: {ERR}; color: white; }}
    QPushButton#flat {{ background: transparent; border: none; color: {c['muted']}; padding: 4px 8px; font-weight: 600; }}
    QPushButton#flat:hover {{ color: {c['hi']}; }}

    QFrame#card, QFrame#accCard {{ background: {c['surface']}; border: 1px solid {c['border']}; border-radius: 16px; }}
    QFrame#accCard:hover {{ border-color: {c['accent']}; }}
    QFrame#card QLabel, QFrame#accCard QLabel {{ background: transparent; border: none; }}
    QFrame#dialogCard {{ background: {c['surface']}; border: 1px solid {c['border']}; border-radius: 18px; }}
    QFrame#dialogCard QLabel {{ background: transparent; border: none; }}
    QFrame#line {{ background: {c['border']}; max-height: 1px; border: none; }}

    QFrame QLabel#dot, QLabel#dot {{ border-radius: 5px; background: {c['muted']}; min-width: 10px; max-width: 10px; min-height: 10px; max-height: 10px; }}
    QFrame QLabel#dot[state="run"], QLabel#dot[state="run"] {{ background: {WARN}; }}
    QFrame QLabel#dot[state="ok"], QLabel#dot[state="ok"] {{ background: {OK}; }}
    QFrame QLabel#dot[state="err"], QLabel#dot[state="err"] {{ background: {ERR}; }}
    QLabel#status {{ color: {c['muted']}; }}
    QLabel#status[state="run"] {{ color: {WARN}; }}
    QLabel#status[state="ok"] {{ color: {OK}; }}
    QLabel#status[state="err"] {{ color: {ERR}; }}

    QTextEdit#console {{ background: {c['surface']}; border: 1px solid {c['border']}; border-radius: 14px; padding: 8px 10px;
        font-family: "Consolas", "Ubuntu Mono", monospace; font-size: 12px; color: {c['muted']}; }}
    QLineEdit, QSpinBox, QComboBox {{ background: {c['surface2']}; border: 1px solid {c['border']}; border-radius: 10px;
        padding: 8px 10px; selection-background-color: {c['accent']}; }}
    QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border-color: {c['accent']}; }}
    QComboBox::drop-down {{ border: none; width: 26px; }}
    QComboBox QAbstractItemView {{ background: {c['surface']}; border: 1px solid {c['border']}; border-radius: 8px;
        selection-background-color: {c['accent']}; selection-color: {c['on_accent']}; padding: 4px; outline: none; }}
    QCheckBox {{ spacing: 10px; }}
    QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 6px; border: 1px solid {c['border']}; background: {c['surface2']}; }}
    QCheckBox::indicator:checked {{ background: {c['accent']}; border-color: {c['accent2']}; }}

    QScrollArea {{ background: transparent; border: none; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: {c['border']}; border-radius: 4px; min-height: 30px; }}
    QScrollBar::handle:vertical:hover {{ background: {c['accent']}; }}
    QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}
    QMessageBox {{ background: {c['surface']}; }}
    QMessageBox QPushButton {{ background: {c['surface2']}; border: 1px solid {c['border']}; border-radius: 8px; padding: 6px 16px; min-width: 70px; }}
    QToolTip {{ background: {c['surface2']}; color: {c['text']}; border: 1px solid {c['border']}; padding: 6px; border-radius: 6px; }}
    """


def repolish(w):
    w.style().unpolish(w); w.style().polish(w)


def card(name="card"):
    f = QFrame(); f.setObjectName(name); return f


def label(text, obj=None, wrap=False):
    l = QLabel(text)
    if obj: l.setObjectName(obj)
    l.setWordWrap(wrap)
    return l


def button(text, obj="ghost"):
    b = QPushButton(text); b.setObjectName(obj); b.setCursor(Qt.PointingHandCursor); return b


# ═══════════════════════════════ ФОНОВЫЕ ЧАСТИЦЫ ═══════════════════════════════

class Particle:
    def __init__(self, w, h, fresh=False):
        self.x = random.uniform(0, max(1, w)); self.y = random.uniform(0, h) if fresh else h + 5
        self.r = random.uniform(1, 2.6); self.vy = random.uniform(0.15, 0.6)
        self.vx = random.uniform(-0.15, 0.15); self.a = random.uniform(0.12, 0.45); self.ph = random.uniform(0, 6.28)


class ParticlesBg(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.parts = []; self.t = 0.0
        self.timer = QTimer(self); self.timer.timeout.connect(self._tick)
        self.set_enabled(SETTINGS.get("particles", True))

    def set_enabled(self, on):
        self.setVisible(on)
        if on: self.timer.start(33)
        else: self.timer.stop()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.parts = [Particle(self.width(), self.height(), True) for _ in range(55)]

    def _tick(self):
        self.t += 0.033
        for p in self.parts:
            p.y -= p.vy; p.x += p.vx
            if p.y < -5: p.__init__(self.width(), self.height())
        self.update()

    def paintEvent(self, e):
        import math
        c = get_colors(); p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); p.setPen(Qt.NoPen)
        for pt in self.parts:
            col = QColor(c["accent2"]); col.setAlphaF(pt.a * (0.6 + 0.4 * math.sin(self.t * 2 + pt.ph)))
            p.setBrush(col); p.drawEllipse(QPointF(pt.x, pt.y), pt.r, pt.r)


# ═══════════════════════════════ КАРТОЧКА ТЕМЫ ═══════════════════════════════

class ThemeGrid(QWidget):
    """Сетка карточек тем, сама перестраивается под ширину окна."""
    def __init__(self, cards):
        super().__init__(); self.setObjectName("page"); self.cards = cards; self.cols = 0
        self.g = QGridLayout(self); self.g.setContentsMargins(0, 0, 0, 0); self.g.setSpacing(14)
        self.g.setAlignment(Qt.AlignLeft | Qt.AlignTop); self.g.setSizeConstraint(QLayout.SetNoConstraint)
        self._relayout(2)

    def minimumSizeHint(self):
        return QSize(224, self.g.sizeHint().height())

    def _relayout(self, cols):
        if cols == self.cols: return
        self.cols = cols
        for c in self.cards: self.g.removeWidget(c)
        for i, c in enumerate(self.cards): self.g.addWidget(c, i // cols, i % cols)
        rows = (len(self.cards) + cols - 1) // cols
        self.setMinimumHeight(rows * 160 + (rows - 1) * 14); self.updateGeometry()

    def resizeEvent(self, e):
        super().resizeEvent(e); self._relayout(max(1, (self.width() + 14) // (210 + 14)))


class ThemeCard(QWidget):
    clicked = Signal(str)

    def __init__(self, key, parent=None):
        super().__init__(parent)
        self.key = key; self.hover = False
        self.setFixedSize(210, 160); self.setCursor(Qt.PointingHandCursor)

    def enterEvent(self, e): self.hover = True; self.update()
    def leaveEvent(self, e): self.hover = False; self.update()
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton: self.clicked.emit(self.key)

    def paintEvent(self, e):
        t = THEMES[self.key]; cur = get_colors(); sel = self.key == CURRENT_THEME
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        outer = QRectF(2, 2, self.width() - 4, self.height() - 4)

        # рамка карточки
        p.setBrush(QColor(cur["surface"]))
        if sel: p.setPen(QPen(QColor(cur["accent2"]), 2))
        elif self.hover: p.setPen(QPen(QColor(cur["accent"]), 1.5))
        else: p.setPen(QPen(QColor(cur["border"]), 1))
        p.drawRoundedRect(outer, 16, 16)

        # мини-превью окна в цветах темы
        pv = QRectF(12, 12, self.width() - 24, 98)
        p.setPen(Qt.NoPen); p.setBrush(QColor(t["bg"])); p.drawRoundedRect(pv, 10, 10)
        sb = QRectF(pv.left(), pv.top(), 52, pv.height())
        p.setBrush(QColor(t["surface"])); p.drawRoundedRect(sb, 10, 10)
        p.drawRect(QRectF(sb.right() - 10, sb.top(), 10, sb.height()))
        g = QLinearGradient(sb.topLeft(), sb.topRight()); g.setColorAt(0, QColor(t["accent"])); g.setColorAt(1, QColor(t["accent2"]))
        p.setBrush(g); p.drawRoundedRect(QRectF(sb.left() + 7, sb.top() + 12, 38, 8), 4, 4)
        p.setBrush(QColor(t["border"]))
        for i in range(3): p.drawRoundedRect(QRectF(sb.left() + 7, sb.top() + 28 + i * 13, 30 - i * 4, 6), 3, 3)
        p.setBrush(g); p.drawRoundedRect(QRectF(sb.left() + 7, sb.bottom() - 18, 38, 10), 5, 5)
        # контент
        p.setBrush(QColor(t["text"])); p.drawRoundedRect(QRectF(sb.right() + 10, pv.top() + 12, 56, 7), 3, 3)
        for i in range(2):
            r = QRectF(sb.right() + 10 + i * 60, pv.top() + 30, 52, 36)
            p.setBrush(QColor(t["surface"])); p.setPen(QPen(QColor(t["border"]), 1)); p.drawRoundedRect(r, 6, 6)
            p.setPen(Qt.NoPen); p.setBrush(QColor(t["accent2"])); p.drawRoundedRect(QRectF(r.left() + 7, r.top() + 8, 18, 7), 3, 3)
            p.setBrush(QColor(t["muted"])); p.drawRoundedRect(QRectF(r.left() + 7, r.top() + 22, 34, 4), 2, 2)
        p.setBrush(QColor(t["surface"])); p.setPen(QPen(QColor(t["border"]), 1))
        p.drawRoundedRect(QRectF(sb.right() + 10, pv.bottom() - 22, pv.right() - sb.right() - 20, 14), 4, 4)

        # подпись
        f = QFont(self.font()); f.setPointSize(10); f.setBold(True); p.setFont(f)
        p.setPen(QColor(cur["text"]))
        p.drawText(QRectF(16, 116, self.width() - 60, 30), Qt.AlignVCenter | Qt.AlignLeft, t["name"])
        # цветные точки-палитра
        for i, k in enumerate(["accent", "accent2"]):
            p.setPen(QPen(QColor(cur["surface"]), 2)); p.setBrush(QColor(t[k]))
            p.drawEllipse(QPointF(self.width() - 40 + i * 12, 131), 7, 7)

        if sel:  # галочка
            cpos = QPointF(pv.right() - 12, pv.top() + 12)
            p.setPen(Qt.NoPen); p.setBrush(QColor(cur["accent2"])); p.drawEllipse(cpos, 10, 10)
            pen = QPen(QColor(cur["on_accent"] if cur["on_accent"] != "#FFFFFF" else "#FFFFFF"), 2.2)
            pen.setCapStyle(Qt.RoundCap); p.setPen(pen)
            p.drawLine(QPointF(cpos.x() - 4.5, cpos.y()), QPointF(cpos.x() - 1, cpos.y() + 3.5))
            p.drawLine(QPointF(cpos.x() - 1, cpos.y() + 3.5), QPointF(cpos.x() + 5, cpos.y() - 3.5))


class Switch(QCheckBox):
    def __init__(self):
        super().__init__(); self.setFixedSize(46, 26); self.setCursor(Qt.PointingHandCursor)

    def hitButton(self, pos): return self.rect().contains(pos)

    def paintEvent(self, e):
        c = get_colors(); p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); p.setPen(Qt.NoPen)
        p.setBrush(QColor(c["accent"] if self.isChecked() else c["border"])); p.drawRoundedRect(self.rect(), 13, 13)
        p.setBrush(QColor("#FFFFFF")); p.drawEllipse(QPointF(33 if self.isChecked() else 13, 13), 10, 10)


# ═══════════════════════════════ ДИАЛОГИ ═══════════════════════════════

class FancyDialog(QDialog):
    def __init__(self, parent=None, width=420):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        outer = QVBoxLayout(self); outer.setContentsMargins(24, 24, 24, 24)
        self.box = card("dialogCard"); self.box.setMinimumWidth(width); outer.addWidget(self.box)
        sh = QGraphicsDropShadowEffect(self.box); sh.setBlurRadius(40); sh.setOffset(0, 8)
        sh.setColor(QColor(0, 0, 0, 160)); self.box.setGraphicsEffect(sh)
        self.lay = QVBoxLayout(self.box); self.lay.setContentsMargins(26, 24, 26, 22); self.lay.setSpacing(16)


class DeleteConfirmDialog(FancyDialog):
    def __init__(self, name, parent=None):
        super().__init__(parent, 340)
        self.lay.addWidget(label("Удалить аккаунт?", "cardTitle"))
        self.lay.addWidget(label(f"«{name}» пропадёт из списка. Окно BlueStacks останется.", "muted", True))
        bl = QHBoxLayout(); bl.addStretch()
        cb = button("Отмена", "flat"); cb.clicked.connect(self.reject)
        db = button("Удалить", "danger"); db.clicked.connect(self.accept)
        bl.addWidget(cb); bl.addWidget(db); self.lay.addLayout(bl)


class AddAccountDialog(FancyDialog):
    def __init__(self, parent=None):
        super().__init__(parent, 420)
        self.lay.addWidget(label("Новый аккаунт", "cardTitle"))

        self.name_edit = QLineEdit(); self.name_edit.setPlaceholderText("Например: main")
        # Список окон берём из bluestacks.conf: показываем имя из менеджера, храним внутреннее (Pie64_5)
        self.instance_edit = QComboBox(); self.instance_edit.setEditable(True)
        for inst in bluestacks.list_instances():
            port = f", порт {inst['port']}" if inst["port"] else ""
            self.instance_edit.addItem(f"{inst['display']}  ({inst['name']}{port})", inst["name"])
        self.instance_edit.lineEdit().setPlaceholderText("Pie64_1 или BlueStacks App Player 1")
        self.port_spin = QSpinBox(); self.port_spin.setRange(0, 65535); self.port_spin.setValue(0)
        self.port_spin.setSpecialValueText("авто"); self.port_spin.setButtonSymbols(QAbstractSpinBox.NoButtons)

        form = QFormLayout(); form.setSpacing(12); form.setLabelAlignment(Qt.AlignLeft)
        form.addRow(label("Имя", "muted"), self.name_edit)
        form.addRow(label("Окно", "muted"), self.instance_edit)
        form.addRow(label("Порт", "muted"), self.port_spin)
        self.lay.addLayout(form)
        ln = QFrame(); ln.setObjectName("line"); self.lay.addWidget(ln)
        self.lay.addWidget(label("Порт определяется сам при каждом запуске. В настройках каждого окна BlueStacks "
                                 "включи: Дополнительно → Android Debug Bridge.", "muted", True))
        bl = QHBoxLayout(); bl.addStretch()
        cb = button("Отмена", "flat"); cb.clicked.connect(self.reject)
        ok = button("Создать", "primary"); ok.clicked.connect(self.accept)
        bl.addWidget(cb); bl.addWidget(ok); self.lay.addLayout(bl)

    def get_data(self):
        cb = self.instance_edit
        text = cb.currentText().strip(); idx = cb.currentIndex()
        if idx >= 0 and cb.itemText(idx) == text:
            instance = cb.itemData(idx)
        else:
            found = bluestacks.resolve_instance(text)
            instance = found["name"] if found else text
        return self.name_edit.text().strip(), self.port_spin.value(), instance


# ═══════════════════════════════ РАБОЧИЙ ПОТОК ═══════════════════════════════

class BotWorker(QThread):
    """Один поток = один аккаунт = одно окно BlueStacks. Потоки работают параллельно."""
    log_signal = Signal(str)
    finished_signal = Signal(str, bool, str)

    def __init__(self, account):
        super().__init__(); self.acc = account; self._stop = False

    def stop(self): self._stop = True

    def run(self):
        name = self.acc["name"]
        log = lambda m: self.log_signal.emit(f"[{name}] {m}")
        try:
            ok, msg, serial = bluestacks.start_account(
                self.acc.get("instance", ""), self.acc.get("port", 0),
                log=log, stop_check=lambda: self._stop, game=self.acc.get("game", "shadowspeak"))
            if ok:
                log(msg)
                farming.farm_account(serial, log=log, stop_check=lambda: self._stop,
                                     features={**self.acc.get("features", {}), "name": self.acc["name"]})
            self.finished_signal.emit(name, ok, msg)
        except Exception as e:
            self.finished_signal.emit(name, False, f"Сбой: {e}")


# ═══════════════════════════════ ГЛАВНОЕ ОКНО ═══════════════════════════════

STATE_TEXT = {"idle": "Остановлен", "run": "Запуск...", "ok": "Работает", "err": "Ошибка"}


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(" "); self.resize(1180, 760); self.setMinimumSize(940, 620)
        self.workers = {}
        self.state = {}             # имя -> (state, текст)
        self.status_widgets = {}    # имя -> {"page": (dot, lbl), "dash": (dot, lbl)}
        self.nav_buttons = {}       # ключ страницы -> кнопка
        self.pages = {}
        self.log_lines = []
        QShortcut(QKeySequence(Qt.Key_F11), self).activated.connect(self.toggle_fullscreen)

        root = QWidget(); root.setObjectName("root"); self.setCentralWidget(root)
        hl = QHBoxLayout(root); hl.setContentsMargins(0, 0, 0, 0); hl.setSpacing(0)

        # ─── сайдбар ───
        self.sidebar = QFrame(); self.sidebar.setObjectName("sidebar"); self.sidebar.setFixedWidth(250)
        sl = QVBoxLayout(self.sidebar); sl.setContentsMargins(16, 18, 16, 18); sl.setSpacing(4)
        sl.addWidget(label("МЕНЮ", "section"))
        for key, text in [("today", "◈   Сегодня"), ("queue", "☰   Очередь"),
                          ("autostart", "⏱   Авто-запуск"), ("settings", "⚙   Настройки")]:
            b = self._nav_btn(text, key); sl.addWidget(b)
        sl.addWidget(label("АККАУНТЫ", "section"))
        self.acc_nav = QVBoxLayout(); self.acc_nav.setSpacing(4); sl.addLayout(self.acc_nav)
        sl.addStretch()
        self.start_btn = button("▶   Запустить всех", "primary"); self.start_btn.setFixedHeight(48)
        self.start_btn.clicked.connect(self.on_start_bots); sl.addWidget(self.start_btn)
        sl.addSpacing(6)
        add_btn = button("＋   Добавить аккаунт", "ghost"); add_btn.setFixedHeight(40)
        add_btn.clicked.connect(self.on_add_account); sl.addWidget(add_btn)
        hl.addWidget(self.sidebar)

        # ─── основная область ───
        self.main = QWidget(); self.main.setObjectName("mainArea"); hl.addWidget(self.main, 1)
        self.particles = ParticlesBg(self.main); self.particles.lower()
        ml = QVBoxLayout(self.main); ml.setContentsMargins(36, 30, 36, 24); ml.setSpacing(18)

        head = QVBoxLayout(); head.setSpacing(2)
        self.page_title = label("", "pageTitle"); self.page_sub = label("", "pageSub")
        head.addWidget(self.page_title); head.addWidget(self.page_sub)
        top_row = QHBoxLayout(); top_row.addLayout(head); top_row.addStretch()
        rep = button("Отчёт об ошибках"); rep.clicked.connect(self.on_report)
        top_row.addWidget(rep, 0, Qt.AlignTop); ml.addLayout(top_row)

        self.stack = QStackedWidget(); ml.addWidget(self.stack, 1)

        # журнал
        con = QVBoxLayout(); con.setSpacing(6)
        ch = QHBoxLayout(); ch.addWidget(label("ЖУРНАЛ", "section")); ch.addStretch()
        clr = button("Очистить", "flat"); clr.clicked.connect(lambda: (self.console.clear(), self.log_lines.clear())); ch.addWidget(clr)
        con.addLayout(ch)
        self.console = QTextEdit(); self.console.setObjectName("console"); self.console.setReadOnly(True)
        self.console.setMinimumHeight(110); self.console.setMaximumHeight(190)
        con.addWidget(self.console); ml.addLayout(con)

        # страницы
        self._build_today(); self._build_placeholder("queue", "☰", "Очередь пуста",
            "Здесь будет порядок прохождения ежедневок по аккаунтам.")
        self._build_placeholder("autostart", "⏱", "Авто-запуск скоро",
            "Можно будет запускать ботов по расписанию — например, каждое утро.")
        self._build_settings()
        for acc in load_accounts(): self._add_account_ui(acc)
        self.refresh_dashboard()
        self.switch_page("today")
        self.log("Добро пожаловать!")

    # ─── утилиты ───
    def _nav_btn(self, text, key):
        b = QPushButton(text); b.setObjectName("navBtn"); b.setCheckable(True); b.setFixedHeight(40)
        b.setCursor(Qt.PointingHandCursor); b.clicked.connect(lambda checked=False, k=key: self.switch_page(k))
        self.nav_buttons[key] = b; return b

    def _scroll_page(self, key):
        page = QWidget(); page.setObjectName("page")
        sa = QScrollArea(); sa.setWidgetResizable(True); sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); sa.setWidget(page); sa.setFrameShape(QFrame.NoFrame)
        self.pages[key] = sa; self.stack.addWidget(sa)
        v = QVBoxLayout(page); v.setContentsMargins(0, 0, 6, 0); v.setSpacing(16); return v

    def log(self, msg):
        farming.write_log(msg)
        if "Анализ аккаунта" in msg and msg.startswith("["): self.show_info(msg[1:msg.index("]")])
        ts = time.strftime("%H:%M:%S"); self.log_lines.append((ts, msg))
        self.log_lines = self.log_lines[-500:]
        self.console.append(self._log_html(ts, msg))

    def _rerender_log(self):
        self.console.clear()
        for ts, msg in self.log_lines: self.console.append(self._log_html(ts, msg))

    def _log_html(self, ts, msg):
        c = get_colors(); m = msg.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        if m.startswith("["):
            end = m.find("]")
            if end > 0:
                m = f"<span style='color:{c['hi']};font-weight:600'>{m[:end+1]}</span>{m[end+1:]}"
        color = ERR if ("ОШИБКА" in msg or "Сбой" in msg) else (OK if "УСПЕХ" in msg else c["text"])
        return f"<span style='color:{c['muted']}'>{ts}</span>&nbsp;&nbsp;<span style='color:{color}'>{m}</span>"

    def resizeEvent(self, e):
        super().resizeEvent(e); self.particles.setGeometry(0, 0, self.main.width(), self.main.height())

    def toggle_fullscreen(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    # ─── страница «Сегодня» ───
    def _build_today(self):
        v = self._scroll_page("today")
        stats = QHBoxLayout(); stats.setSpacing(14); self.stat_labels = {}
        for key, cap in [("total", "АККАУНТОВ"), ("run", "РАБОТАЮТ"), ("err", "ОШИБОК")]:
            c = card(); c.setMinimumHeight(100); cl = QVBoxLayout(c); cl.setContentsMargins(20, 16, 20, 16)
            n = label("0", "statNum"); cl.addWidget(n); cl.addWidget(label(cap, "statCap"))
            self.stat_labels[key] = n; stats.addWidget(c)
        v.addLayout(stats)
        v.addWidget(label("АККАУНТЫ", "section"))
        self.dash_grid_host = QWidget(); self.dash_grid_host.setObjectName("page")
        self.dash_grid = QGridLayout(self.dash_grid_host); self.dash_grid.setContentsMargins(0, 0, 0, 0)
        self.dash_grid.setSpacing(14); v.addWidget(self.dash_grid_host); v.addStretch()

    def refresh_dashboard(self):
        while self.dash_grid.count():
            w = self.dash_grid.takeAt(0).widget()
            if w: w.deleteLater()
        for d in self.status_widgets.values(): d.pop("dash", None)
        accs = load_accounts()
        if not accs:
            c = card(); cl = QVBoxLayout(c); cl.setContentsMargins(30, 30, 30, 30); cl.setAlignment(Qt.AlignCenter)
            ic = label("◈", "bigIcon"); ic.setAlignment(Qt.AlignCenter); cl.addWidget(ic)
            t = label("Пока нет аккаунтов", "cardTitle"); t.setAlignment(Qt.AlignCenter); cl.addWidget(t)
            s = label("Добавь первый аккаунт и привяжи к нему окно BlueStacks", "muted"); s.setAlignment(Qt.AlignCenter); cl.addWidget(s)
            b = button("＋   Добавить аккаунт", "primary"); b.clicked.connect(self.on_add_account)
            bw = QHBoxLayout(); bw.addStretch(); bw.addWidget(b); bw.addStretch(); cl.addSpacing(8); cl.addLayout(bw)
            self.dash_grid.addWidget(c, 0, 0)
        cols = 2
        for i, acc in enumerate(accs):
            name = acc["name"]
            c = card("accCard"); cl = QVBoxLayout(c); cl.setContentsMargins(18, 16, 18, 16); cl.setSpacing(6)
            top = QHBoxLayout(); dot = QLabel(); dot.setObjectName("dot"); top.addWidget(dot)
            top.addSpacing(4); top.addWidget(label(name, "cardTitle")); top.addStretch()
            cl.addLayout(top)
            cl.addWidget(label(self._instance_title(acc.get("instance", "")), "muted"))
            st = label("", "status"); cl.addWidget(st)
            bl = QHBoxLayout(); bl.setSpacing(8)
            rb = button("▶  Запустить", "ghost"); rb.clicked.connect(lambda checked=False, n=name: self.start_account(n))
            ob = button("Открыть  →", "flat"); ob.clicked.connect(lambda checked=False, n=name: self.switch_page(f"acc_{n}"))
            bl.addWidget(rb); bl.addStretch(); bl.addWidget(ob); cl.addSpacing(6); cl.addLayout(bl)
            self.status_widgets.setdefault(name, {})["dash"] = (dot, st)
            self.dash_grid.addWidget(c, i // cols, i % cols)
            self._apply_status(name)
        self._update_stats()

    def _update_stats(self):
        accs = load_accounts()
        self.stat_labels["total"].setText(str(len(accs)))
        self.stat_labels["run"].setText(str(sum(1 for w in self.workers.values() if w.isRunning())))
        self.stat_labels["err"].setText(str(sum(1 for s, _ in self.state.values() if s == "err")))

    # ─── заглушки ───
    def _build_placeholder(self, key, icon, title, text):
        v = self._scroll_page(key)
        c = card(); cl = QVBoxLayout(c); cl.setContentsMargins(30, 40, 30, 40); cl.setAlignment(Qt.AlignCenter)
        for w, a in [(label(icon, "bigIcon"), 0), (label(title, "cardTitle"), 0), (label(text, "muted", True), 0)]:
            w.setAlignment(Qt.AlignCenter); cl.addWidget(w)
        v.addWidget(c); v.addStretch()

    # ─── настройки ───
    def _build_settings(self):
        v = self._scroll_page("settings")
        tabs = QTabWidget(); v.addWidget(tabs)
        def tab(title):
            w = QWidget(); w.setObjectName("page"); lay = QVBoxLayout(w); tabs.addTab(w, title); return lay
        themes, fx, mine, about = tab("Темы"), tab("Эффекты"), tab("Своя тема"), tab("О программе")
        self.ct = dict(CUSTOM); self.ct_btns = {}
        self.ct_name = QLineEdit(self.ct["name"]); mine.addWidget(self.ct_name)
        for key, title in (("accent", "Основной цвет"), ("accent2", "Дополнительный цвет"), ("base", "Фон")):
            b = button(title, "ghost"); b.clicked.connect(lambda checked=False, k=key: self.pick_color(k))
            self.ct_btns[key] = b; mine.addWidget(b)
        self.paint_ct_buttons()
        for title, fn in (("Применить тему", self.apply_custom), ("Сохранить тему в файл…", self.save_theme_file),
                          ("Загрузить тему из файла…", self.load_theme_file)):
            b = button(title); b.clicked.connect(fn); mine.addWidget(b)
        mine.addStretch()
        self.theme_cards = []
        for key in THEMES:
            tc = ThemeCard(key); tc.clicked.connect(self.set_theme); self.theme_cards.append(tc)
        themes.addWidget(ThemeGrid(self.theme_cards)); themes.addStretch()
        cb = QCheckBox("Летающие частицы на фоне"); cb.setChecked(SETTINGS.get("particles", True))
        cb.toggled.connect(self.set_particles); fx.addWidget(cb)
        fx.addWidget(label("На слабом ПК с несколькими окнами лучше выключить.", "muted", True)); fx.addStretch()
        about.addWidget(label("Отчёт об ошибках — кнопка справа сверху.", "muted", True)); about.addStretch()

    def paint_ct_buttons(self):
        for k, b in self.ct_btns.items():
            c = self.ct[k]; lum = int(c[1:3], 16) * .3 + int(c[3:5], 16) * .6 + int(c[5:7], 16) * .1
            b.setStyleSheet(f"background:{c}; color:{'#000' if lum > 140 else '#FFF'}; border:1px solid #888;")

    def pick_color(self, key):
        c = QColorDialog.getColor(QColor(self.ct[key]), self)
        if c.isValid():
            self.ct[key] = c.name().upper(); self.paint_ct_buttons()

    def apply_custom(self):
        global CURRENT_THEME
        self.ct["name"] = self.ct_name.text().strip() or "Своя тема"
        SETTINGS["custom_theme"] = dict(self.ct); save_settings(SETTINGS)
        THEMES["custom"] = make_theme(**self.ct); CURRENT_THEME = ""
        self.set_theme("custom")

    def save_theme_file(self):
        self.ct["name"] = self.ct_name.text().strip() or "Своя тема"
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить тему", "theme.json", "JSON (*.json)")
        if path:
            with open(path, "w", encoding="utf-8") as fh: json.dump(self.ct, fh, ensure_ascii=False, indent=1)

    def load_theme_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Загрузить тему", "", "JSON (*.json)")
        if not path: return
        try:
            with open(path, encoding="utf-8") as fh: d = json.load(fh)
            assert all(re.fullmatch(r"#[0-9A-Fa-f]{6}", str(d[k])) for k in ("accent", "accent2", "base"))
        except Exception:
            return QMessageBox.warning(self, "Ошибка", "Это не файл темы.")
        self.ct = {"name": str(d.get("name", "Своя тема")), **{k: str(d[k]).upper() for k in ("accent", "accent2", "base")}}
        self.ct_name.setText(self.ct["name"]); self.paint_ct_buttons(); self.apply_custom()

    def set_theme(self, key):
        global CURRENT_THEME
        if key == CURRENT_THEME: return
        CURRENT_THEME = key; SETTINGS["theme"] = key; save_settings(SETTINGS)
        QApplication.instance().setStyleSheet(build_qss(get_colors()))
        for tc in self.theme_cards: tc.update()
        self.particles.update(); self._rerender_log()
        self._fade(self.main, 260)
        self.log(f"Тема: {THEMES[key]['name']}")

    def set_particles(self, on):
        SETTINGS["particles"] = on; save_settings(SETTINGS); self.particles.set_enabled(on)

    # ─── аккаунты ───
    def _instance_title(self, instance):
        d = bluestacks.resolve_instance(instance)
        return f"{d['display']}  ·  {d['name']}" if d else f"{instance}  ·  не найдено в BlueStacks"

    def _add_account_ui(self, acc):
        name = acc["name"]; key = f"acc_{name}"
        b = self._nav_btn(f"◦   {name}", key); self.acc_nav.addWidget(b)
        v = self._scroll_page(key)
        c = card(); cl = QVBoxLayout(c); cl.setContentsMargins(24, 20, 24, 20); cl.setSpacing(12)
        top = QHBoxLayout(); dot = QLabel(); dot.setObjectName("dot"); top.addWidget(dot); top.addSpacing(4)
        st = label("", "status"); st.setStyleSheet("font-weight: 700;"); top.addWidget(st); top.addStretch()
        cl.addLayout(top)
        ln = QFrame(); ln.setObjectName("line"); cl.addWidget(ln)
        port = acc.get("port", 0)
        for cap, val in [("Окно BlueStacks", self._instance_title(acc.get("instance", ""))),
                         ("Порт ADB", str(port) if port else "авто"),
                         ("Боёв проведено", str(acc.get("battles", 0)))]:
            row = QHBoxLayout(); row.addWidget(label(cap, "muted")); row.addStretch(); row.addWidget(label(val)); cl.addLayout(row)
        bl = QHBoxLayout(); bl.setSpacing(10)
        rb = button("▶   Запустить", "primary"); rb.clicked.connect(lambda checked=False, n=name: self.start_account(n))
        db = button("Удалить", "danger"); db.clicked.connect(lambda checked=False, n=name: self.delete_account(n))
        sb = button("■   Стоп"); sb.clicked.connect(lambda checked=False, n=name: n in self.workers and self.workers[n].stop())
        bl.addWidget(rb); bl.addWidget(sb); bl.addStretch(); bl.addWidget(db); cl.addSpacing(6); cl.addLayout(bl)
        v.addWidget(c)
        self.feat_ui = getattr(self, "feat_ui", {}); self.feat_ui[name] = {}
        at = QTabWidget(); v.addWidget(at); pg = QWidget(); v1 = QVBoxLayout(pg); v1.setContentsMargins(0, 12, 0, 0)
        at.addTab(pg, "Функции"); v.addStretch()
        self.acc_tabs = getattr(self, "acc_tabs", {}); self.acc_tabs[name] = at
        v1.addWidget(label("ФУНКЦИИ", "section"))
        fc = card(); fl = QVBoxLayout(fc); fl.setContentsMargins(24, 18, 24, 18); fl.setSpacing(14)
        saved = {**farming.FEATURES, **acc.get("features", {})}
        for fkey, title in [("afk", "Забирать АФК-прибыль"), ("mail", "Забирать почту"),
                            ("story", "Авто-сюжетка"),
                            ("quests", "Авто-квесты"), ("recruit", "Авто-рекрут (обновление тратит золото)"),
                            ("synth", "Авто-синтез"), ("territory", "Территория испытаний"), ("guild", "Вклад в гильдию"), ("human", "Вести себя как человек (паузы, мисклики)")]:
            row = QHBoxLayout(); row.addWidget(label(title)); row.addStretch()
            sw = Switch(); sw.setChecked(saved[fkey]); self.feat_ui[name][fkey] = sw
            sw.toggled.connect(lambda on, n=name, k=fkey: self.set_feature(n, k, on))
            row.addWidget(sw); fl.addLayout(row)
        lv = QComboBox(); self.feat_ui[name]["guild_level"] = lv
        for val, title in [("low", "Низкий — серебро"), ("mid", "Средний — 100 золота"), ("high", "Высокий — 300 золота")]:
            lv.addItem(title, val)
        lv.setCurrentIndex(lv.findData(saved["guild_level"]))
        lv.activated.connect(lambda i, n=name, c=lv: self.set_feature(n, "guild_level", c.itemData(i)))
        row = QHBoxLayout(); row.addWidget(label("Размер вклада")); row.addStretch(); row.addWidget(lv); fl.addLayout(row)
        v1.addWidget(fc)
        v1.addWidget(label("ИГРА", "section"))
        gc = QComboBox(); self.feat_ui[name]["game"] = gc
        for key, (title, _pkg) in bluestacks.GAMES.items():
            gc.addItem(title, key)
        gc.setCurrentIndex(max(gc.findData(acc.get("game", "shadowspeak")), 0))
        gc.activated.connect(lambda i, n=name, c=gc: update_account(n, game=c.itemData(i)))
        v1.addWidget(gc)
        v1.addWidget(label("ОКНО BLUESTACKS ДЛЯ ЭТОГО АККАУНТА", "section"))
        combo = QComboBox()
        for d in bluestacks.list_instances():
            combo.addItem(f"{d['display']}  ·  {d['name']}", d["name"])
        combo.setCurrentIndex(combo.findData(acc["instance"]))
        combo.activated.connect(lambda i, n=name, c=combo: update_account(n, instance=c.itemData(i), port=0))
        v1.addWidget(combo)
        cr = QHBoxLayout()
        for title, fn in (("Сохранить конфиг…", self.save_config), ("Загрузить конфиг…", self.load_config)):
            b = button(title, "ghost"); b.clicked.connect(lambda checked=False, n=name, fn=fn: fn(n)); cr.addWidget(b)
        cr.addStretch(); v1.addLayout(cr); v1.addStretch()
        self.show_info(name)
        self.status_widgets.setdefault(name, {})["page"] = (dot, st)
        self.state.setdefault(name, ("idle", STATE_TEXT["idle"]))
        self._apply_status(name)

    def show_info(self, name):
        at, path = getattr(self, "acc_tabs", {}).get(name), farming.info_path(name)
        if not at or not os.path.isfile(path + ".png"): return
        self.info_pages = getattr(self, "info_pages", {})
        if name not in self.info_pages:
            pg = QWidget(); lay = QVBoxLayout(pg); lay.setContentsMargins(0, 12, 0, 0)
            w = (QLabel(), QLabel(), label("", "muted", True))
            for x in w: lay.addWidget(x)
            lay.addStretch(); at.addTab(pg, "Информация"); self.info_pages[name] = w
        for lbl, suffix in zip(self.info_pages[name][:2], (".png", "_lvl.png")):
            if os.path.isfile(path + suffix):
                lbl.setPixmap(QPixmap(path + suffix).scaledToWidth(520, Qt.SmoothTransformation))
        if os.path.isfile(path + ".txt"):
            with open(path + ".txt", encoding="utf-8") as fh: self.info_pages[name][2].setText(fh.read())

    def save_config(self, name):
        acc = next(a for a in load_accounts() if a["name"] == name)
        data = {"features": {**farming.FEATURES, **acc.get("features", {})}, "game": acc.get("game", "shadowspeak")}
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить конфиг", "config.json", "JSON (*.json)")
        if path:
            with open(path, "w", encoding="utf-8") as fh: json.dump(data, fh, ensure_ascii=False, indent=1)

    def load_config(self, name):
        path, _ = QFileDialog.getOpenFileName(self, "Загрузить конфиг", "", "JSON (*.json)")
        if not path: return
        try:
            with open(path, encoding="utf-8") as fh: data = json.load(fh)
            feats = data["features"]
        except Exception:
            return QMessageBox.warning(self, "Ошибка", "Это не файл конфига.")
        ui = self.feat_ui.get(name, {})
        for key, val in feats.items():
            w = ui.get(key)
            if isinstance(w, QCheckBox): w.setChecked(bool(val))
            elif w is not None and w.findData(val) >= 0:
                w.setCurrentIndex(w.findData(val)); self.set_feature(name, key, val)
        if "game" in ui and ui["game"].findData(data.get("game")) >= 0:
            ui["game"].setCurrentIndex(ui["game"].findData(data["game"])); update_account(name, game=data["game"])

    def set_feature(self, name, key, on):
        acc = next((a for a in load_accounts() if a["name"] == name), None)
        if acc:
            update_account(name, features={**acc.get("features", {}), key: on})

    def on_report(self):
        try:
            QMessageBox.information(self, "Отчёт готов", f"Файл сохранён:\n{farming.make_report()}")
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось создать отчёт: {e}")

    def delete_account(self, name):
        if name in self.workers and self.workers[name].isRunning():
            QMessageBox.warning(self, "Ошибка", "Аккаунт сейчас работает — дождись окончания."); return
        if not DeleteConfirmDialog(name, self).exec(): return
        remove_account(name); key = f"acc_{name}"
        if key in self.pages:
            self.stack.removeWidget(self.pages[key]); self.pages[key].deleteLater(); del self.pages[key]
        if key in self.nav_buttons:
            self.nav_buttons[key].deleteLater(); del self.nav_buttons[key]
        self.status_widgets.pop(name, None); self.state.pop(name, None)
        self.refresh_dashboard(); self.switch_page("today"); self.log(f"Удалён: {name}")

    def on_add_account(self):
        d = AddAccountDialog(self)
        if not d.exec(): return
        name, port, instance = d.get_data()
        if not (name and instance):
            QMessageBox.warning(self, "Ошибка", "Укажи имя и окно BlueStacks"); return
        ok, msg = add_account(name, port, instance)
        if not ok: QMessageBox.warning(self, "Ошибка", msg); return
        acc = next(a for a in load_accounts() if a["name"] == name)
        self._add_account_ui(acc); self.refresh_dashboard(); self.switch_page(f"acc_{name}")
        self.log(f"Добавлен: {name} ({self._instance_title(instance)})")

    # ─── навигация ───
    def switch_page(self, key):
        if key not in self.pages: return
        for k, b in self.nav_buttons.items(): b.setChecked(k == key)
        titles = {"today": ("Сегодня", "Сводка по всем аккаунтам"), "queue": ("Очередь", "Порядок выполнения"),
                  "autostart": ("Авто-запуск", "Расписание"), "settings": ("Настройки", "Внешний вид и поведение")}
        t, s = titles.get(key, (key[4:], "Аккаунт"))
        self.page_title.setText(t); self.page_sub.setText(s)
        self.stack.setCurrentWidget(self.pages[key]); self._fade(self.stack.currentWidget(), 220)

    def _fade(self, w, ms):
        eff = QGraphicsOpacityEffect(w); w.setGraphicsEffect(eff)
        an = QPropertyAnimation(eff, b"opacity", w); an.setDuration(ms)
        an.setStartValue(0.0); an.setEndValue(1.0); an.setEasingCurve(QEasingCurve.OutCubic)
        an.finished.connect(lambda: w.setGraphicsEffect(None)); an.start()

    # ─── статусы ───
    def _set_status(self, name, state, text=None):
        self.state[name] = (state, text or STATE_TEXT[state]); self._apply_status(name); self._update_stats()

    def _apply_status(self, name):
        state, text = self.state.get(name, ("idle", STATE_TEXT["idle"]))
        for dot, lbl in self.status_widgets.get(name, {}).values():
            dot.setProperty("state", state); lbl.setProperty("state", state); lbl.setText(text)
            repolish(dot); repolish(lbl)

    def _update_start_btn(self):
        running = sum(1 for w in self.workers.values() if w.isRunning())
        self.start_btn.setText(f"●   Работают: {running}" if running else "▶   Запустить всех")

    # ─── запуск ───
    def start_account(self, name):
        if name in self.workers and self.workers[name].isRunning():
            self.log(f"[{name}] уже запущен"); return
        acc = next((a for a in load_accounts() if a["name"] == name), None)
        if not acc: return
        w = BotWorker(acc)
        w.log_signal.connect(self.log); w.finished_signal.connect(self.on_bot_finished)
        self.workers[name] = w; self._set_status(name, "run"); w.start(); self._update_start_btn()

    def on_start_bots(self):
        accs = load_accounts()
        if not accs:
            QMessageBox.warning(self, "Ошибка", "Сначала добавь аккаунт!"); return
        for acc in accs: self.start_account(acc["name"])

    def on_bot_finished(self, name, success, msg):
        self.show_info(name)
        self.log(f"[{name}] {'УСПЕХ' if success else 'ОШИБКА'}: {msg}")
        self._set_status(name, "ok" if success else "err", msg)
        QTimer.singleShot(50, lambda: (self._update_start_btn(), self._update_stats()))

    def closeEvent(self, e):
        for w in self.workers.values(): w.stop()
        for w in self.workers.values(): w.wait(3000)
        super().closeEvent(e)


_main_window = None


def show_main_window():
    """Вызывается из splash.py внутри уже работающего app.exec()."""
    global _main_window
    app = QApplication.instance()
    app.setStyleSheet(build_qss(get_colors()))
    _main_window = MainWindow(); _main_window.show()
    return _main_window


def run():
    app = QApplication.instance() or QApplication([])
    show_main_window(); app.exec()


if __name__ == "__main__":
    run()
