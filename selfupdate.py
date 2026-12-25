"""Скачивает новый exe в фоне. Новая версия заработает со следующего запуска."""
import hashlib
import json
import os
import sys
import threading
import urllib.request

API = "https://api.github.com/repos/K1rig4M/AFK/releases?per_page=30"


def current_build():
    try:
        with open(os.path.join(sys._MEIPASS, "build.txt"), encoding="utf-8-sig") as f:
            return int(f.read().strip())
    except (OSError, ValueError, AttributeError):
        return 0


def newest(releases, current):
    best = None
    for r in releases:
        tag = r.get("tag_name", "")
        if r.get("draft") or r.get("prerelease") or not tag.startswith("build-"):
            continue
        number = int(tag[6:])
        for asset in r.get("assets", []):
            if asset["name"] == "App.exe" and number > current:
                best, current = asset, number
    return best


def update():
    exe = sys.executable
    new, old = exe + ".new", exe + ".old"
    try:
        if os.path.exists(old):
            os.remove(old)
        with urllib.request.urlopen(API, timeout=20) as r:
            asset = newest(json.load(r), current_build())
        if not asset:
            return
        sha = hashlib.sha256()
        with urllib.request.urlopen(asset["browser_download_url"], timeout=60) as r, open(new, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
                sha.update(chunk)
        if os.path.getsize(new) != asset["size"]:
            return
        if asset.get("digest") and asset["digest"] != "sha256:" + sha.hexdigest():
            return
        os.rename(exe, old)
        try:
            os.rename(new, exe)
        except OSError:
            os.rename(old, exe)
    except Exception as e:  # нет интернета и т.п.: работаем на старой версии
        print("Обновление не удалось:", e)


def start():
    if getattr(sys, "frozen", False):
        threading.Thread(target=update, daemon=True).start()
