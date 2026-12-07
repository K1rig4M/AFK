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

if IS_WINDOWS:
    BS_DIR      = r"C:\Program Files\BlueStacks_nxt"
    ADB_PATH    = os.path.join(BS_DIR, "HD-Adb.exe")
    PLAYER_PATH = os.path.join(BS_DIR, "HD-Player.exe")
else:
    BS_DIR      = ""
    ADB_PATH    = "adb"
    PLAYER_PATH = ""

GAME_PACKAGE  = "com.palmjoytech.shadowspeak" 

ACCOUNTS_FILE = os.path.join(BASE_DIR, "accounts.json")
TEMPLATES_DIR = os.path.join(BUNDLE_DIR, "assets", "templates")

FARM_LOOP_DELAY = 3
MAX_BATTLE_TIME = 420
MATCH_THRESHOLD = 0.75
