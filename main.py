import importlib.util
import os
import sys

import updater

# чтобы PyInstaller вшил это в exe: обновляемые файлы он не анализирует
import cv2, numpy, platform, pytesseract, traceback, zipfile  # noqa: E401,F401


class _UpdatesFinder:
    """Если в updates/ есть свежий gui.py/bluestacks.py — импортируем его вместо вшитого в exe."""
    @classmethod
    def find_spec(cls, name, path=None, target=None):
        if name in updater.UPDATABLE:
            p = os.path.join(updater.UPDATE_DIR, name + ".py")
            if os.path.isfile(p):
                return importlib.util.spec_from_file_location(name, p)
        return None




def _drop_stale_updates():
    """После установки нового exe старые файлы из updates/ не должны его перекрывать."""
    if not getattr(sys, "frozen", False):
        return
    import selfupdate
    marker = os.path.join(updater.UPDATE_DIR, "build.txt")
    build = str(selfupdate.current_build())
    try:
        with open(marker, encoding="utf-8") as f:
            if f.read() == build:
                return
    except OSError:
        pass
    os.makedirs(updater.UPDATE_DIR, exist_ok=True)
    for name in [n + ".py" for n in updater.UPDATABLE] + ["version.txt"]:
        path = os.path.join(updater.UPDATE_DIR, name)
        if os.path.isfile(path):
            os.remove(path)
    with open(marker, "w", encoding="utf-8") as f:
        f.write(build)


_drop_stale_updates()

sys.meta_path.insert(0, _UpdatesFinder)

import selfupdate

from splash import run_splash_and_update

if __name__ == "__main__":
    import selfupdate
    if selfupdate.offer():
        sys.exit(0)
    run_splash_and_update()
