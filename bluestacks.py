import subprocess
import os
import time
from config import ADB_PATH, GAME_PACKAGE, PLAYER_PATH

def adb(port: int, *args, timeout=15):
    device_id = f"127.0.0.1:{port}"
    cmd = [ADB_PATH, "-s", device_id] + list(args)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, r.stdout + r.stderr
    except subprocess.TimeoutExpired: return False, "ADB timeout"
    except FileNotFoundError: return False, f"ADB не найден: {ADB_PATH}"

def connect_to_port(port: int):
    """Принудительно подключаемся к порту"""
    try:
        subprocess.run([ADB_PATH, "connect", f"127.0.0.1:{port}"], capture_output=True, text=True, timeout=10)
        time.sleep(1)
        return True
    except:
        return False

def check_instance(port: int):
    connect_to_port(port)
    ok, out = adb(port, "get-state", timeout=5)
    return ok and "device" in out

def launch_bluestacks(port: int):
    if not os.path.exists(PLAYER_PATH):
        return False, f"BlueStacks не найден: {PLAYER_PATH}"
    cmd = [PLAYER_PATH, "--instance", "Nougat64", "--instance-port", str(port)]
    try:
        subprocess.Popen(cmd)
        return True, "BlueStacks запускается..."
    except Exception as e:
        return False, str(e)

def launch_game(port: int):
    # 1. Обязательно подключаемся
    if not connect_to_port(port):
        return False, f"Не удалось подключиться к порту {port}"
    
    # 2. Ждем загрузки лаунчера (до 90 сек)
    start_time = time.time()
    while time.time() - start_time < 90:
        ok, focus = adb(port, "shell", "dumpsys", "window", "|", "grep", "mCurrentFocus", timeout=5)
        if "launcher" in focus.lower() or "home" in focus.lower():
            break
        time.sleep(3)
    else:
        return False, f"BlueStacks на порту {port} не загрузился за 90 секунд"

    # 3. Запускаем игру
    return adb(port, "shell", "monkey", "-p", GAME_PACKAGE, "-c", "android.intent.category.LAUNCHER", "1")

def is_game_running(port: int):
    connect_to_port(port)
    ok, out = adb(port, "shell", "pidof", GAME_PACKAGE)
    return ok and out.strip().isdigit()
