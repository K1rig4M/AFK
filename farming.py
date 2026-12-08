import os, random, subprocess, time
import config, bluestacks

try:
    import cv2
    import numpy as np
except Exception:
    cv2 = np = None

ERR_DIR = os.path.join(config.BASE_DIR, "errors")
LOG_FILE = os.path.join(config.BASE_DIR, "app.log")
FEATURES = {"afk": True, "mail": True, "story": False, "human": True}
MAX_FIGHTS = 20


def write_log(msg):
    try:
        if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 2_000_000:
            os.replace(LOG_FILE, LOG_FILE + ".old")
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except OSError:
        pass


def screencap(serial):
    r = subprocess.run([config.ADB_PATH, "-s", serial, "exec-out", "screencap", "-p"],
                       capture_output=True, timeout=20, creationflags=bluestacks._NO_WINDOW)
    return r.stdout


class Stop(Exception):
    pass


class Bot:
    def __init__(self, serial, log, stop_check, human):
        self.serial, self.log, self.stop_check, self.human = serial, log, stop_check, human
        self.scale, self.img, self.png, self.tpl = 1.0, None, b"", {}

    def sleep(self, sec):
        end = time.time() + sec * (random.uniform(0.8, 1.5) if self.human else 1)
        while time.time() < end:
            if self.stop_check():
                raise Stop
            time.sleep(0.2)

    def grab(self):
        if self.stop_check():
            raise Stop
        self.png = screencap(self.serial)
        img = cv2.imdecode(np.frombuffer(self.png, np.uint8), cv2.IMREAD_COLOR) if self.png else None
        if img is None:
            raise RuntimeError("Не удалось снять экран")
        self.scale = img.shape[1] / 860
        self.img = cv2.resize(img, (860, round(img.shape[0] / self.scale)))

    def template(self, name):
        if name not in self.tpl:
            for d in (os.path.join(config.BASE_DIR, "updates", "templates"), config.TEMPLATES_DIR):
                path = os.path.join(d, name + ".png")
                if os.path.isfile(path):
                    # imdecode вместо imread: пути с русскими буквами
                    with open(path, "rb") as f:
                        self.tpl[name] = cv2.imdecode(np.frombuffer(f.read(), np.uint8), 1)
                    break
            else:
                raise RuntimeError(f"Нет шаблона {name}.png")
        return self.tpl[name]

    def find(self, *names):
        for name in names:
            for k in (1.0, 0.95, 1.05, 0.9, 1.1):
                t = self.template(name)
                if k != 1.0:
                    t = cv2.resize(t, None, fx=k, fy=k)
                _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(self.img, t, cv2.TM_CCOEFF_NORMED))
                if score >= 0.84:
                    return x + t.shape[1] // 2, y + t.shape[0] // 2
        return None

    def tap(self, pos, pause=1.5):
        x, y = pos
        if self.human:
            if random.random() < 0.05:  # мисклик: чуть мимо, потом как надо
                self._input(x + random.choice((-1, 1)) * random.randint(25, 45), y + random.randint(-15, 15))
                self.sleep(0.8)
                self.grab()  # мисклик мог что-то открыть
            x += random.randint(-12, 12)
            y += random.randint(-8, 8)
        self._input(x, y)
        self.sleep(pause)

    def _input(self, x, y):
        bluestacks.shell(self.serial, f"input tap {int(x * self.scale)} {int(y * self.scale)}")

    def save_error(self, why):
        self.log(f"ОШИБКА: {why}")
        try:
            os.makedirs(ERR_DIR, exist_ok=True)
            with open(os.path.join(ERR_DIR, time.strftime("%m%d_%H%M%S.png")), "wb") as f:
                f.write(self.png)
            for old in sorted(os.listdir(ERR_DIR))[:-15]:
                os.remove(os.path.join(ERR_DIR, old))
        except OSError:
            pass

    def popup(self, afk):
        """Закрывает всплывающее окно, если оно есть."""
        if self.find("afk_title"):
            self.log("АФК-прибыль получена")
            self.tap((430, 450))
        elif p := self.find("take"):
            self.tap(p if afk else (225, 1110))
        elif p := self.find("close1", "close2", "close3"):
            self.log("Закрываю окно")
            self.tap(p)
        else:
            return False
        return True

    def login(self, afk):
        end, calm = time.time() + 240, 0
        while time.time() < end:
            self.grab()
            if self.popup(afk):
                calm = 0
            elif self.find("server"):
                self.log("Захожу на сервер")
                self.tap((430, 1722), 6)
            elif self.find("konoha", "battle"):
                calm += 1
                if calm >= 3:
                    return True
                self.sleep(2)
            else:
                calm = 0
                self.sleep(3)
        self.save_error("не дождался главного экрана игры")
        return False

    def go(self, tab, marker, afk):
        """Переходит на вкладку нижнего меню и ждёт нужную кнопку."""
        for _ in range(10):
            self.grab()
            if self.popup(afk):
                continue
            if p := self.find(marker):
                return p
            if p := self.find("back") or self.find(tab):
                self.tap(p, 2.5)
            else:
                self.sleep(2)
        self.save_error(f"не нашёл на экране: {marker}")
        return None

    def mail(self, afk):
        if not (p := self.go("konoha", "mail", afk)):
            return
        self.tap(p, 2.5)
        self.grab()
        if not (p := self.find("take_all")):
            return self.save_error("почта не открылась")
        self.tap(p, 3)
        self.tap((430, 1700))  # закрыть список полученного
        self.grab()
        self.popup(afk)
        self.grab()
        if p := self.find("back"):
            self.tap(p)
        self.log("Почта забрана")

    def afk(self):
        if not self.go("battle", "boss", True):
            return
        self.tap((390, 1470), 2.5)  # сундук над наградами
        for _ in range(3):
            self.grab()
            if not self.popup(True):
                break

    def story(self, afk):
        if not self.go("battle", "boss", afk):
            return
        fights = fails = idle = 0
        end = time.time() + 1800
        while fights < MAX_FIGHTS and time.time() < end:
            self.grab()
            if p := self.find("fight"):  # раньше popup: у меню отряда тоже есть крестик
                self.tap(p, 4)
                fights, fails = fights + 1, 0
                self.log(f"Бой {fights}")
            elif self.find("in_battle"):
                idle = 0
                self.sleep(4)
            elif self.popup(afk):
                continue
            elif p := self.find("boss"):
                if fails >= 3:
                    self.log("Бой больше недоступен")
                    break
                fails += 1
                self.tap(p, 3)
            else:  # экран наград или что-то незнакомое
                idle += 1
                if idle > 8:
                    self.save_error("незнакомый экран в сюжетке")
                    break
                self.tap((430, 450), 3)
        self.log(f"Сюжетка закончена, боёв: {fights}")


def farm_account(serial, log=print, stop_check=lambda: False, features=None):
    if cv2 is None:
        log("ОШИБКА: этот exe старый, скачай новый из GitHub Actions")
        return
    f = {**FEATURES, **(features or {})}
    bot = Bot(serial, log, stop_check, f["human"])
    try:
        if not bot.login(f["afk"]):
            return
        if f["afk"]:
            bot.afk()
        if f["mail"]:
            bot.mail(f["afk"])
        if f["story"]:
            bot.story(f["afk"])
    except Stop:
        log("Остановлено")
    except Exception as e:
        import traceback
        write_log(traceback.format_exc())
        bot.save_error(str(e))


def make_report():
    """Собирает zip с логами и скриншотами в папку Загрузки."""
    import zipfile
    folder = os.path.join(os.path.expanduser("~"), "Downloads")
    if not os.path.isdir(folder):
        folder = config.BASE_DIR
    path = os.path.join(folder, time.strftime("report_%Y%m%d_%H%M%S.zip"))
    devices = bluestacks.devices()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("info.txt", f"windows: {config.IS_WINDOWS}\nopencv: {cv2 is not None}\n"
                   f"instances: {bluestacks.list_instances()}\ndevices: {devices}\n")
        for name in ("app.log", "app.log.old", "accounts.json", "settings.json", "updates/version.txt"):
            full = os.path.join(config.BASE_DIR, name)
            if os.path.isfile(full):
                z.write(full, name)
        if os.path.isdir(ERR_DIR):
            for n in os.listdir(ERR_DIR):
                z.write(os.path.join(ERR_DIR, n), "errors/" + n)
        for serial, state in devices.items():
            if state == "device":
                try:
                    z.writestr(f"now_{serial.replace(':', '_')}.png", screencap(serial))
                except Exception:
                    pass
    return path
