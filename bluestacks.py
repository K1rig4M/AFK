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

def wait_for_device(port: int, max_wait: int = 60):
    """Ждем, пока BlueStacks не будет готов принять команду"""
    start_time = time.time()
    while time.time() - start_time < max_wait:
        # Пробуем подключиться
        subprocess.run([ADB_PATH, "connect", f"127.0.0.1:{port}"], capture_output=True, text=True)
        time.sleep(1) # Даем ADB секунду на обработку
        ok, out = adb(port, "get-state", timeout=5)
        if ok and "device" in out:
            return True
        time.sleep(2) # Ждем перед следующей попыткой
    return False

def launch_game(port: int):
    # Ждем, пока устройство реально не появится (до 60 секунд)
    if not wait_for_device(port):
        return False, f"BlueStacks не ответил за 60 секунд (порт {port})"
    
    # Теперь запускаем игру
    return adb(port, "shell", "monkey", "-p", GAME_PACKAGE, "-c", "android.intent.category.LAUNCHER", "1")

def is_game_running(port: int):
    ok, out = adb(port, "shell", "pidof", GAME_PACKAGE)
    return ok and out.strip().isdigit()
