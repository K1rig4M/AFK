import os
import sys
import threading

from . import config
from .device import Stopped
from .tasks import Bot

HELP = """python -m afk_features <команда> [аргументы]
  connect            подключиться к BlueStacks по ADB
  shot               сохранить calib.png и вывести размер экрана
  color X Y          цвет пикселя (X,Y в координатах 860x1920)
  tap ИМЯ            нажать кнопку из конфига (например nav_trial)
  territory | quests | recruit | synth | all
  splash [стиль]     sharingan|matrix|sakura|shuriken|random
  gui                отдельное окно управления
"""


def main():
    a = sys.argv[1:]
    if not a:
        return print(HELP)
    cmd, rest = a[0], a[1:]
    cfg = config.load()
    if not os.path.exists(config.CONFIG_PATH):
        config.save(cfg)

    if cmd == "splash":
        from PySide6.QtWidgets import QApplication
        from .splash import run_splash
        app = QApplication(sys.argv)
        s = run_splash(rest[0] if rest else "random", auto_ms=4000)
        s.auto_close = True
        return app.exec()
    if cmd == "gui":
        from PySide6.QtWidgets import QApplication
        from .gui import FeaturesPanel
        app = QApplication(sys.argv)
        w = FeaturesPanel(cfg)
        w.show()
        return app.exec()

    bot = Bot(cfg, log=print, stop=threading.Event())
    d = bot.d
    try:
        d.connect()
        if cmd == "connect":
            return
        if cmd == "shot":
            img = d.shot()
            img.save("calib.png")
            return print("calib.png", img.size)
        if cmd == "color":
            img = d.shot()
            return print(d.rgb_ref(img, int(rest[0]), int(rest[1])))
        if cmd == "tap":
            return d.tap(rest[0])
        if cmd == "all":
            return bot.run_all()
        if cmd in ("territory", "quests", "recruit", "synth"):
            return getattr(bot, cmd)()
        print(HELP)
    except Stopped:
        print("Остановлено")
    except KeyboardInterrupt:
        d.stop.set()
        print("Прервано")


main()
