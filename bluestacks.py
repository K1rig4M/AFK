import subprocess
import os
import time
from config import ADB_PATH, GAME_PACKAGE, PLAYER_PATH

def adb(port: int, *args, timeout=15):
    cmd = [ADB_PATH, "-s", f"127.0.0.1:{port}"] + list(args)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, r.stdout + r.stderr
    except subprocess.TimeoutExpired: return False, "ADB timeout"
    except FileNotFoundError: return False, f"ADB не найден: {ADB_PATH}"

def check_instance(port: int):
    ok, out = adb(port, "get-state")
    return ok and "device" in out

def launch_bluestacks(port: int):
    if not os.path.exists(PLAYER_PATH):
        return False, f"BlueStacks не найден: {PLAYER_PATH}"
    cmd = [PLAYER_PATH, "--instance", "Nougat64"]
    try:
        subprocess.Popen(cmd)
        return True, "BlueStacks запускается..."
    except Exception as e:
        return False, str(e)

def launch_game(port: int):
    # Сначала принудительно подключаемся к BlueStacks
    subprocess.run([ADB_PATH, "connect", f"127.0.0.1:{port}"], capture_output=True, text=True)
    time.sleep(1) # Даем время на подключение
    # Теперь запускаем игру
    return adb(port, "shell", "monkey", "-p", GAME_PACKAGE, "-c", "android.intent.category.LAUNCHER", "1")

def is_game_running(port: int):
    ok, out = adb(port, "shell", "pidof", GAME_PACKAGE)
    return ok and out.strip().isdigit()
