import threading
import time

from . import vision


class Stopped(Exception):
    pass


class Bot:
    """База для любой игры. log и stop позволяют управлять из окна или с сервера."""

    def __init__(self, device, storage, settings, log=print, stop=None):
        self.device, self.storage, self.settings = device, storage, settings
        self.log, self.stop = log, stop or threading.Event()

    def sleep(self, sec):
        if self.stop.wait(sec):
            raise Stopped()

    def screen(self):
        self.sleep(0)
        img = self.device.shot()
        return img, vision.lines(img)

    def text(self, rows):
        return " ".join(w[0] for r in rows for w in r).lower()

    def click(self, *phrases, timeout=8, lowest=True, wait=1.5):
        """Ждёт любую из надписей и нажимает на неё. Если не дождался, False."""
        end = time.time() + timeout
        while True:
            _, rows = self.screen()
            for phrase in phrases:
                hits = vision.find(rows, phrase)
                if hits:
                    x, y, _line = hits[-1 if lowest else 0]
                    self.device.tap(x, y)
                    self.sleep(wait)
                    return True
            if time.time() >= end:
                return False
            self.sleep(1)

    def need(self, *phrases, **kw):
        if not self.click(*phrases, **kw):
            raise RuntimeError(f"не найдена кнопка: {' / '.join(phrases)}")
