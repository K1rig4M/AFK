import io
import os
import random
import subprocess
import threading
import time

from PIL import Image

from .config import REF_W, REF_H


class Stopped(Exception):
    pass


def is_blue(c):
    return c[2] > c[0] + 50 and c[2] > 110


def is_orange(c):
    return c[0] > 200 and 100 < c[1] < 215 and c[2] < 100


def is_gold(c):
    return c[0] > 200 and c[1] > 150 and c[2] < 90


class Device:
    def __init__(self, cfg, log=print, stop=None):
        self.cfg, self.log = cfg, log
        self.stop = stop or threading.Event()
        self.size = None

    def _run(self, args, timeout=30, raw=False):
        kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
        r = subprocess.run([self.cfg["adb_path"], *args], capture_output=True,
                           timeout=timeout, **kw)
        return r.stdout if raw else r.stdout.decode("utf-8", "ignore")

    def connect(self):
        out = self._run(["connect", self.cfg["serial"]])
        self.log(f"ADB: {out.strip()}")
        return "connected" in out.lower()

    def adb(self, *a, **k):
        return self._run(["-s", self.cfg["serial"], *a], **k)

    def shot(self):
        for _ in range(3):
            self.check()
            raw = self.adb("exec-out", "screencap", "-p", raw=True, timeout=20)
            for data in (raw, raw.replace(b"\r\n", b"\n")):
                try:
                    img = Image.open(io.BytesIO(data)).convert("RGB")
                    self.size = img.size
                    return img
                except Exception:
                    continue
            time.sleep(0.5)
        raise RuntimeError("Не удалось получить скриншот (проверьте ADB/serial)")

    def _xy(self, pt):
        if isinstance(pt, str):
            pt = self.cfg["points"][pt]
        if self.size is None:
            self.shot()
        w, h = self.size
        return int(pt[0] * w), int(pt[1] * h)

    def rgb(self, img, pt):
        x, y = self._xy(pt)
        return img.getpixel((min(x, img.width - 1), min(y, img.height - 1)))

    def rgb_ref(self, img, x, y):
        return self.rgb(img, (x / REF_W, y / REF_H))

    def check(self):
        if self.stop.is_set():
            raise Stopped()

    def sleep(self, sec):
        end = time.time() + sec
        while time.time() < end:
            self.check()
            time.sleep(min(0.1, max(0, end - time.time())))

    def tap(self, pt, wait=0.8):
        self.check()
        x, y = self._xy(pt)
        j = self.cfg["jitter_px"]
        x += random.randint(-j, j)
        y += random.randint(-j, j)
        self.adb("shell", "input", "tap", str(x), str(y))
        self.sleep(wait)

    def swipe(self, a, b, ms=400, wait=0.8):
        x1, y1 = self._xy(a)
        x2, y2 = self._xy(b)
        self.adb("shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(ms))
        self.sleep(wait)

    def start_app(self):
        self.adb("shell", "monkey", "-p", self.cfg["package"],
                 "-c", "android.intent.category.LAUNCHER", "1")
