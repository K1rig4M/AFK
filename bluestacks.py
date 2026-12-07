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

def launch_bluestacks(port: int, instance_name: str = "Pie64"):
    if not os.path.exists(PLAYER_PATH):
        return False, f"BlueStacks не найден: {PLAYER_PATH}"
    
    # Запускаем окно по имени
    cmd = [PLAYER_PATH, "--instance", instance_name]
    
    try:
        subprocess.Popen(cmd)
        return True, f"Окно {instance_name} запускается..."
    except Exception as e:
        return False, str(e)

def launch_game(port: int):
    if not connect_to_port(port):
        return False, f"Не удалось подключиться к порту {port}. Убедитесь, что окно BlueStacks с этим портом открыто."
    
    start_time = time.time()
    while time.time() - start_time < 90:
        ok, out = adb(port, "get-state", timeout=5)
        if ok and "device" in out:
            break
        time.sleep(3)
    else:
        return False, f"BlueStacks на порту {port} не отвечает за 90 секунд"

    ok, focus = adb(port, "shell", "dumpsys", "window", "|", "grep", "mCurrentFocus", timeout=5)
    if "launcher" not in focus.lower() and "home" not in focus.lower():
        adb(port, "shell", "input", "keyevent", "3")
        time.sleep(3)

    return adb(port, "shell", "monkey", "-p", GAME_PACKAGE, "-c", "android.intent.category.LAUNCHER", "1")

def is_game_running(port: int):
    connect_to_port(port)
    ok, out = adb(port, "shell", "pidof", GAME_PACKAGE)
    return ok and out.strip().isdigit()
