"""
Авто-апдейтер. ВАЖНО: в PyInstaller --onefile модули импортируются из архива внутри exe,
а не из .py рядом с ним. Поэтому скачиваем файлы в папку updates/ рядом с exe,
а main.py ставит перехватчик импорта, который берёт их оттуда.
"""
import os
import sys
import urllib.request

REPO_URL = "https://raw.githubusercontent.com/K1rig4M/AFK/main/"

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPDATE_DIR = os.path.join(BASE_DIR, "updates")
VERSION_FILE = os.path.join(UPDATE_DIR, "version.txt")
UPDATABLE = ["config", "accounts", "bluestacks", "farming", "gui"]


def _get(name, timeout):
    req = urllib.request.Request(REPO_URL + name + "?nocache=1",
                                 headers={"Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def get_local_version():
    try:
        with open(VERSION_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return "0"


def check_and_update():
    if not getattr(sys, "frozen", False):
        return "ok", "Режим разработки, обновление пропущено"
    try:
        remote_v = _get("version.txt", 5).strip()
    except Exception:
        return "ok", "Нет интернета, запускаем текущую версию"
    if remote_v == get_local_version():
        return "ok", f"Последняя версия {remote_v}"

    # Сначала качаем всё в память: если что-то упадёт, старые файлы не испортятся
    files = {}
    for mod in UPDATABLE:
        try:
            files[mod] = _get(mod + ".py", 15)
        except Exception as e:
            return "error", f"Ошибка скачивания {mod}.py: {e}"
    tdir = os.path.join(UPDATE_DIR, "templates")
    os.makedirs(tdir, exist_ok=True)
    try:
        for name in _get("assets/templates/list.txt", 15).split():
            with urllib.request.urlopen(REPO_URL + "assets/templates/" + name, timeout=15) as r:
                data = r.read()
            with open(os.path.join(tdir, name), "wb") as f:
                f.write(data)
    except Exception as e:
        return "error", f"Ошибка скачивания картинок: {e}"
    for mod, content in files.items():
        with open(os.path.join(UPDATE_DIR, mod + ".py"), "w", encoding="utf-8") as f:
            f.write(content)
    with open(VERSION_FILE, "w", encoding="utf-8") as f:
        f.write(remote_v)
    return "updated", f"Обновлено до {remote_v}"
