import subprocess
import os
import time
import re
from config import ADB_PATH, GAME_PACKAGE, PLAYER_PATH

def get_emulator_name():
    """Ищем активные устройства вида emulator-XXXX"""
    try:
        result = subprocess.run([ADB_PATH, "devices"], capture_output=True, text=True, timeout=5)
        matches = re.findall(r"(emulator-\d+)\s+device", result.stdout)
        return matches
    except:
        return []

def adb(device_id: str, *args, timeout=15):
    cmd = [ADB_PATH, "-s", device_id] + list(args)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, r.stdout + r.stderr
    except subprocess.TimeoutExpired: return False, "ADB timeout"
    except FileNotFoundError: return False, f"ADB не найден: {ADB_PATH}"

def connect_to_port(port: int):
    """Принудительно подключаемся к нужному порту"""
    try:
        subprocess.run([ADB_PATH, "connect", f"127.0.0.1:{port}"], capture_output=True, text=True, timeout=10)
        return True
    except:
        return False

def wait_for_launcher(port: int, max_wait: int = 90):
    """Ждем, пока загрузится лаунчер на указанном порту"""
    start_time = time.time()
    while time.time() - start_time < max_wait:
        # Пробуем подключиться к порту
        connect_to_port(port)
        time.sleep(1)
        # Проверяем, есть ли устройство
        ok, out = adb(f"127.0.0.1:{port}", "get-state", timeout=5)
        if ok and "device" in out:
            # Проверяем, что на экране лаунчер
            ok, current_focus = adb(f"127.0.0.1:{port}", "shell", "dumpsys", "window", "|", "grep", "mCurrentFocus")
            if "launcher" in current_focus.lower() or "home" in current_focus.lower():
                return f"127.0.0.1:{port}"
        time.sleep(2)
    return None

def launch_game(port: int):
    # Ждем, пока загрузится лаунчер на указанном порту
    device = wait_for_launcher(port)
    if not device:
        return False, f"BlueStacks на порту {port} не загрузился за 90 секунд"
    
    # Запускаем игру
    return adb(device, "shell", "monkey", "-p", GAME_PACKAGE, "-c", "android.intent.category.LAUNCHER", "1")

def check_instance(port: int):
    # Проверяем, доступен ли порт
    connect_to_port(port)
    ok, out = adb(f"127.0.0.1:{port}", "get-state", timeout=5)
    return ok and "device" in out

def launch_bluestacks(port: int):
    if not os.path.exists(PLAYER_PATH):
        return False, f"BlueStacks не найден: {PLAYER_PATH}"
    # Запускаем с указанием порта
    cmd = [PLAYER_PATH, "--instance", "Nougat64", "--instance-port", str(port)]
    try:
        subprocess.Popen(cmd)
        return True, "BlueStacks запускается..."
    except Exception as e:
        return False, str(e)

def is_game_running(port: int):
    device = f"127.0.0.1:{port}"
    ok, out = adb(device, "shell", "pidof", GAME_PACKAGE)
    return ok and out.strip().isdigit()
