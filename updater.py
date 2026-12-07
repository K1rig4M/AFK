import os
import urllib.request

REPO_URL = "https://raw.githubusercontent.com/K1rig4M/AFK/main/"
VERSION_FILE = "version.txt"

def get_local_version():
    if os.path.exists(VERSION_FILE):
        with open(VERSION_FILE, "r") as f:
            return f.read().strip()
    return "1.0.0"

def check_and_update():
    try:
        local_v = get_local_version()
        try:
            req = urllib.request.Request(REPO_URL + VERSION_FILE)
            with urllib.request.urlopen(req, timeout=5) as resp:
                remote_v = resp.read().decode().strip()
        except:
            return "ok", "Нет интернета, запускаем локальную версию"

        if remote_v != local_v:
            files_to_update = ["gui.py", "bluestacks.py", "config.py", "farming.py"]
            for filename in files_to_update:
                try:
                    req = urllib.request.Request(REPO_URL + filename)
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        content = resp.read().decode()
                    with open(filename, "w", encoding="utf-8") as f:
                        f.write(content)
                except Exception as e:
                    return "error", f"Ошибка скачивания {filename}: {e}"
            
            with open(VERSION_FILE, "w", encoding="utf-8") as f:
                f.write(remote_v)
            return "updated", f"Обновлено до {remote_v}"
        else:
            return "ok", "Последняя версия"
    except Exception as e:
        return "error", str(e)
