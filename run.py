import importlib
import sys

import pytesseract

from core import vision
from core.device import Device
from storage import JsonStorage

DEVICE = {"adb": r"C:\Program Files\BlueStacks_nxt\HD-Adb.exe", "serial": "127.0.0.1:5555",
          "tesseract": r"C:\Program Files\Tesseract-OCR\tesseract.exe"}


def main():
    if len(sys.argv) < 3:
        sys.exit("python run.py shadows territory|quests|recruit|synth|find ТЕКСТ")
    name, command = sys.argv[1], sys.argv[2]
    storage = JsonStorage()
    cfg = storage.load("device", DEVICE)
    pytesseract.pytesseract.tesseract_cmd = cfg["tesseract"]
    module = importlib.import_module(f"games.{name}.game")
    device = Device(cfg["adb"], cfg["serial"])
    if not device.connect():
        sys.exit("Нет подключения к BlueStacks (включите ADB в настройках)")
    game = module.Game(device, storage, storage.load(name, module.DEFAULTS))
    if command == "find":
        print(vision.find(game.screen()[1], " ".join(sys.argv[3:])))
    elif command in ("territory", "quests", "recruit", "synth"):
        getattr(game, command)()
    else:
        sys.exit("Неизвестная команда")


if __name__ == "__main__":
    main()
