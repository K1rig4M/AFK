import os
import sys

IS_WINDOWS = sys.platform.startswith("win")
IS_LINUX   = sys.platform.startswith("linux")

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
    BUNDLE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    BUNDLE_DIR = BASE_DIR


def _reg_value(name, default):
    """Читает путь BlueStacks 5 из реестра (на случай установки не в Program Files)."""
    if not IS_WINDOWS:
        return default
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\BlueStacks_nxt") as k:
            val, _ = winreg.QueryValueEx(k, name)
            return val.rstrip("\\/") or default
    except OSError:
        return default


if IS_WINDOWS:
    BS_DIR      = _reg_value("InstallDir", r"C:\Program Files\BlueStacks_nxt")
    BS_DATA_DIR = _reg_value("UserDefinedDir", r"C:\ProgramData\BlueStacks_nxt")
    ADB_PATH    = os.path.join(BS_DIR, "HD-Adb.exe")
    PLAYER_PATH = os.path.join(BS_DIR, "HD-Player.exe")
    BS_CONF     = os.path.join(BS_DATA_DIR, "bluestacks.conf")
else:
    BS_DIR      = ""
    BS_DATA_DIR = ""
    ADB_PATH    = "adb"
    PLAYER_PATH = ""
    BS_CONF     = os.path.join(BASE_DIR, "bluestacks.conf")  # для отладки на Linux можно положить копию

GAME_PACKAGE  = "com.palmjoytech.shadowspeak"

ACCOUNTS_FILE = os.path.join(BASE_DIR, "accounts.json")
TEMPLATES_DIR = os.path.join(BUNDLE_DIR, "assets", "templates")

# Тайминги запуска
BOOT_TIMEOUT       = 180   # сек: ждать загрузку Android
LAUNCH_STAGGER     = 8     # сек: пауза между стартами окон, чтобы не душить ПК
HOME_TIMEOUT       = 30    # сек: ждать лаунчер после KEYCODE_HOME
GAME_START_TIMEOUT = 40    # сек: ждать процесс игры

FARM_LOOP_DELAY = 3
MAX_BATTLE_TIME = 420
MATCH_THRESHOLD = 0.75
