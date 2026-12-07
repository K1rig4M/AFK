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

def launch_bluestacks(port: int):
    # Больше не запускаем BlueStacks сами, ждем, пока пользователь откроет окно
    return True, f"Ожидание окна BlueStacks с портом {port} (откройте его вручную)"

def launch_game(port: int):
    # 1. Подключаемся к порту
    if not connect_to_port(port):
        return False, f"Не удалось подключиться к порту {port}. Убедитесь, что окно BlueStacks с этим портом открыто."
    
    # 2. Ждем загрузки (проверяем, что устройство онлайн)
    start_time = time.time()
    while time.time() - start_time < 90:
        ok, out = adb(port, "get-state", timeout=5)
        if ok and "device" in out:
            break
        time.sleep(3)
    else:
        return False, f"BlueStacks на порту {port} не отвечает за 90 секунд"

    # 3. Умное нажатие "Домой": проверяем, где мы находимся
    # Если мы в магазине приложений, нажимаем "Домой"
    ok, focus = adb(port, "shell", "dumpsys", "window", "|", "grep", "mCurrentFocus", timeout=5)
    if "launcher" not in focus.lower() and "home" not in focus.lower():
        # Мы не в главном меню, нажимаем кнопку "Домой" (KEYCODE_HOME = 3)
        adb(port, "shell", "input", "keyevent", "3")
        time.sleep(3) # Даем время на переход

    # 4. Запускаем игру
    return adb(port, "shell", "monkey", "-p", GAME_PACKAGE, "-c", "android.intent.category.LAUNCHER", "1")

def is_game_running(port: int):
    connect_to_port(port)
    ok, out = adb(port, "shell", "pidof", GAME_PACKAGE)
    return ok and out.strip().isdigit()
