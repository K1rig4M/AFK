"""Окно обновления перед заставкой: предлагает скачать новый exe, показывает прогресс, перезапускает."""
import hashlib
import json
import os
import subprocess
import sys
import urllib.request

API = "https://api.github.com/repos/K1rig4M/AFK/releases?per_page=30"


def current_build():
    try:
        with open(os.path.join(sys._MEIPASS, "build.txt"), encoding="utf-8-sig") as f:
            return int(f.read().strip())
    except (OSError, ValueError, AttributeError):
        return 0


def newest(releases, current):
    """Самый свежий App.exe новее текущей сборки: (номер, файл) или None."""
    best = None
    for r in releases:
        tag = r.get("tag_name", "")
        if r.get("draft") or r.get("prerelease") or not tag.startswith("build-"):
            continue
        number = int(tag[6:])
        for asset in r.get("assets", []):
            if asset["name"] == "App.exe" and number > current:
                best, current = (number, asset), number
    return best


def download(asset, path, progress, cancelled):
    sha, done = hashlib.sha256(), 0
    with urllib.request.urlopen(asset["browser_download_url"], timeout=60) as r, open(path, "wb") as f:
        while chunk := r.read(1 << 18):
            if cancelled():
                raise RuntimeError("отменено")
            f.write(chunk)
            sha.update(chunk)
            done += len(chunk)
            progress(done, asset["size"])
    if done != asset["size"]:
        raise RuntimeError("файл скачался не полностью")
    if asset.get("digest") and asset["digest"] != "sha256:" + sha.hexdigest():
        raise RuntimeError("контрольная сумма не совпала")


def install(exe):
    """Windows разрешает переименовать запущенный exe, поэтому меняем файлы местами."""
    old = exe + ".old"
    if os.path.exists(old):
        os.remove(old)
    os.rename(exe, old)
    try:
        os.rename(exe + ".new", exe)
    except OSError:
        os.rename(old, exe)
        raise


def restart(exe):
    env = {**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}
    subprocess.Popen([exe], env=env, close_fds=True)


def offer():
    """True, если запущена новая версия и эту надо закрыть."""
    if not getattr(sys, "frozen", False):
        return False
    exe = sys.executable
    try:
        if os.path.exists(exe + ".old"):
            os.remove(exe + ".old")
    except OSError:
        pass
    try:
        with urllib.request.urlopen(API, timeout=6) as r:
            found = newest(json.load(r), current_build())
    except Exception as e:  # нет интернета: просто запускаемся
        print("Проверка обновлений не удалась:", e)
        return False
    if not found:
        return False

    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    try:
        window = make_window(exe, *found)
        return window.exec() == 1
    finally:
        app.setQuitOnLastWindowClosed(True)


def make_window(exe, number, asset):
    from PySide6.QtCore import Qt, QThread, QTimer, Signal, QRectF
    from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
    from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QProgressBar, QPushButton,
                                   QVBoxLayout)
    from splash import find_art, load_font

    class Loader(QThread):
        progress = Signal(int, int)
        result = Signal(str)
        cancel = False

        def run(self):
            try:
                download(asset, exe + ".new", self.progress.emit, lambda: self.cancel)
                install(exe)
                self.result.emit("")
            except Exception as e:
                self.result.emit(str(e))

    class UpdateWindow(QDialog):
        def __init__(self):
            super().__init__()
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
            self.setAttribute(Qt.WA_TranslucentBackground)
            self.setWindowTitle("Обновление AFK")
            self.setFixedSize(520, 300)
            self.art = QPixmap(find_art())
            self.loader = None
            title_font, text_font = load_font("Comfortaa.ttf"), load_font("Manrope.ttf")
            self.setStyleSheet(f"""
                QLabel {{ color: white; font-family: '{text_font}'; font-size: 13px; }}
                QLabel#title {{ font-family: '{title_font}'; font-size: 26px; }}
                QPushButton {{ font-family: '{text_font}'; font-size: 13px; border-radius: 19px;
                               padding: 0 26px; min-height: 38px; }}
                QPushButton#main {{ background: white; color: #2A1B55; border: none; font-weight: bold; }}
                QPushButton#main:hover {{ background: #E9DDFF; }}
                QPushButton#ghost {{ background: transparent; color: white;
                                     border: 1px solid rgba(255,255,255,110); }}
                QPushButton#ghost:hover {{ background: rgba(255,255,255,35); }}
                QProgressBar {{ background: rgba(255,255,255,55); border: none; border-radius: 3px; }}
                QProgressBar::chunk {{ background: white; border-radius: 3px; }}
            """)
            layout = QVBoxLayout(self)
            layout.setContentsMargins(36, 32, 36, 30)
            layout.addStretch()
            self.title = QLabel("Есть обновление")
            self.title.setObjectName("title")
            size = asset["size"] / 1048576
            self.info = QLabel(f"Новая сборка {number}, размер {size:.0f} МБ. Скачать сейчас?")
            self.info.setWordWrap(True)
            self.bar = QProgressBar()
            self.bar.setRange(0, 1000)
            self.bar.setTextVisible(False)
            self.bar.setFixedHeight(6)
            self.bar.hide()
            self.yes = QPushButton("Обновить")
            self.yes.setObjectName("main")
            self.no = QPushButton("Не сейчас")
            self.no.setObjectName("ghost")
            self.yes.clicked.connect(self.begin)
            self.no.clicked.connect(self.reject)
            buttons = QHBoxLayout()
            buttons.addWidget(self.yes)
            buttons.addWidget(self.no)
            buttons.addStretch()
            for w in (self.title, self.info, self.bar):
                layout.addWidget(w)
                layout.addSpacing(8)
            layout.addSpacing(8)
            layout.addLayout(buttons)

        def paintEvent(self, event):
            p = QPainter(self)
            p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
            path = QPainterPath()
            path.addRoundedRect(QRectF(self.rect()), 24, 24)
            p.setClipPath(path)
            p.fillRect(self.rect(), QColor("#2A2148"))
            if not self.art.isNull():
                art = self.art.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                p.drawPixmap((self.width() - art.width()) // 2, (self.height() - art.height()) // 2, art)
            shade = QLinearGradient(0, 0, 0, self.height())
            shade.setColorAt(0, QColor(18, 12, 38, 60))
            shade.setColorAt(1, QColor(18, 12, 38, 245))
            p.fillRect(self.rect(), shade)
            p.setPen(QPen(QColor(255, 255, 255, 50), 1))
            p.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 24, 24)

        def begin(self):
            self.title.setText("Скачиваю обновление")
            self.info.setText("Подключаюсь…")
            self.bar.setValue(0)
            self.bar.show()
            self.yes.hide()
            self.no.setText("Отмена")
            self.loader = Loader()
            self.loader.progress.connect(self.on_progress)
            self.loader.result.connect(self.on_result)
            self.loader.start()

        def on_progress(self, done, total):
            self.bar.setValue(done * 1000 // total)
            self.info.setText(f"{done * 100 // total}%  ·  {done / 1048576:.0f} из {total / 1048576:.0f} МБ")

        def on_result(self, error):
            if error:
                self.title.setText("Не получилось обновить")
                self.info.setText(f"Ошибка: {error}. Можно повторить или запустить текущую версию.")
                self.bar.hide()
                self.yes.setText("Повторить")
                self.yes.show()
                self.no.setText("Запустить без обновления")
                return
            self.bar.setValue(1000)
            self.title.setText("Готово")
            self.info.setText("Запускаю новую версию…")
            self.no.hide()
            QTimer.singleShot(1200, self.launch)

        def launch(self):
            try:
                restart(exe)
                self.accept()
            except OSError as e:
                self.info.setText(f"Обновление установлено. Откройте программу ещё раз. ({e})")
                self.no.setText("Закрыть")
                self.no.show()
                self.no.clicked.disconnect()
                self.no.clicked.connect(lambda: sys.exit(0))

        def reject(self):
            if self.loader and self.loader.isRunning():
                self.loader.cancel = True
                self.loader.wait()
                if not os.path.exists(exe + ".old"):
                    super().reject()
                return
            super().reject()

    return UpdateWindow()
