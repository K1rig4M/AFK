import io
import os
import subprocess

from PIL import Image


class Device:
    def __init__(self, adb, serial):
        self.adb, self.serial = adb, serial

    def _run(self, *args):
        kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
        return subprocess.run([self.adb, *args], capture_output=True, timeout=30, **kw).stdout

    def connect(self):
        return b"connected" in self._run("connect", self.serial)

    def shot(self):
        raw = self._run("-s", self.serial, "exec-out", "screencap", "-p")
        return Image.open(io.BytesIO(raw)).convert("RGB")

    def tap(self, x, y):
        self._run("-s", self.serial, "shell", "input", "tap", str(int(x)), str(int(y)))
