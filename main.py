import importlib.util
import os
import sys

import updater

# чтобы PyInstaller вшил это в exe: обновляемые файлы он не анализирует
import cv2, numpy, platform, traceback, zipfile  # noqa: E401,F401


class _UpdatesFinder:
    """Если в updates/ есть свежий gui.py/bluestacks.py — импортируем его вместо вшитого в exe."""
    @classmethod
    def find_spec(cls, name, path=None, target=None):
        if name in updater.UPDATABLE:
            p = os.path.join(updater.UPDATE_DIR, name + ".py")
            if os.path.isfile(p):
                return importlib.util.spec_from_file_location(name, p)
        return None


sys.meta_path.insert(0, _UpdatesFinder)

import ui_auto
ui_auto.install()
import selfupdate
selfupdate.start()

from splash import run_splash_and_update

if __name__ == "__main__":
    run_splash_and_update()
