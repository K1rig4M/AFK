import base64, zlib, os, random, re, subprocess, sys, time
from difflib import SequenceMatcher
import config, bluestacks

try:
    import cv2
    import numpy as np
except Exception:
    cv2 = np = None

try:
    import pytesseract
except Exception:
    pytesseract = None

ERR_DIR = os.path.join(config.BASE_DIR, "errors")
LOG_FILE = os.path.join(config.BASE_DIR, "app.log")
FEATURES = {"afk": True, "mail": True, "story": False, "human": True,
            "guild": False, "guild_level": "low",
            "quests": False, "recruit": False, "synth": False, "territory": False,
            "rewards": [60, 120, 300, 600]}
MAX_FIGHTS = 20
# буквы слова «Вперед», 96x24 точки
FORWARD_WORD = "eNptzzEOwjAMBVBLDGWInI4MloPEJTxYEXfhAh0zpNCjcZQegdFDBKS0akHCkq2nP32/DNYpZbPFL/Nft0Yh7ExKY+FpysFTX1zmnBJ753IkctoXQkJlqU6xCgWzVk+pW+zJKwgm2Gu3+rBYMVcbs2dQiiBqkb0fVCOkqxFhM6ogPG5nAAegtdp4mitOvl9m57rDcTO0s7vtuR/L574BdVcwxw=="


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


def ocr_ready():
    if pytesseract is None:
        return False
    base = getattr(sys, "_MEIPASS", None)
    folder = os.path.join(base, "tesseract") if base else r"C:\Program Files\Tesseract-OCR"
    if os.path.isdir(folder):
        pytesseract.pytesseract.tesseract_cmd = os.path.join(folder, "tesseract.exe")
        os.environ["TESSDATA_PREFIX"] = os.path.join(folder, "tessdata")
    try:
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def _norm(s):
    return re.sub(r"[^a-zа-я0-9]", "", s.lower().replace("ё", "е"))


def text_rows(img, scale=2):
    """Строки текста на картинке: [(слово, x, y, ширина, высота), ...]."""
    gray = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), None, fx=scale, fy=scale)
    result = []
    for variant in (gray, 255 - gray):
        d = pytesseract.image_to_data(variant, lang="rus+eng", config="--psm 11",
                                      output_type=pytesseract.Output.DICT)
        rows = {}
        for i, word in enumerate(d["text"]):
            if _norm(word):
                key = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
                box = [d[k][i] / scale for k in ("left", "top", "width", "height")]
                rows.setdefault(key, []).append((word, *box))
        result += rows.values()
    return result


def find_text(rows, phrase):
    """Где написана фраза: [(x, y, вся строка)], сверху вниз."""
    target, n, found = _norm(phrase), len(phrase.split()), []
    for row in rows:
        for i in range(len(row) - n + 1):
            part = row[i:i + n]
            text = _norm("".join(w[0] for w in part))
            if SequenceMatcher(None, text, target).ratio() >= (1.0 if len(target) <= 4 else 0.75):
                x = (part[0][1] + part[-1][1] + part[-1][3]) / 2
                found.append((x, part[0][2] + part[0][4] / 2, " ".join(w[0] for w in row)))
    return sorted(found, key=lambda m: m[1])


class Stop(Exception):
    pass


class Bot:
    def __init__(self, serial, log, stop_check, human):
        self.serial, self.log, self.stop_check, self.human = serial, log, stop_check, human
        self.scale, self.img, self.png, self.tpl = 1.0, None, b"", {}
        self.k, self.locked, self.afk_got, self.errors = 1.0, False, False, 0
        self.collect, self.path = False, None

    def sleep(self, sec):
        end = time.time() + sec * (random.uniform(0.8, 1.2) if self.human else 1)
        while time.time() < end:
            if self.stop_check():
                raise Stop
            time.sleep(0.2)

    def grab(self):
        if self.stop_check():
            raise Stop
        img = None
        for _ in range(4):
            try:
                self.png = screencap(self.serial)
                img = cv2.imdecode(np.frombuffer(self.png, np.uint8), cv2.IMREAD_COLOR) if self.png else None
            except Exception:
                img = None
            if img is not None:
                break
            subprocess.run([config.ADB_PATH, "connect", self.serial], capture_output=True, timeout=15,
                           creationflags=bluestacks._NO_WINDOW)
            self.sleep(1)
        if img is None:
            raise RuntimeError("Не удалось снять экран")
        self.scale = img.shape[1] / 860
        self.img = cv2.resize(img, (860, round(img.shape[0] / self.scale)))
        self.small = cv2.resize(self.img, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)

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
        # ищем на уменьшенной копии (быстро); масштаб подбирается один раз
        for k in ((self.k,) if self.locked else (1.0, 0.95, 1.05, 0.9, 1.1)):
            for name in names:
                full = cv2.resize(self.template(name), None, fx=k, fy=k)
                t = cv2.resize(full, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
                _, rough, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(self.small, t, cv2.TM_CCOEFF_NORMED))
                if rough < 0.6:
                    continue
                # точная проверка только рядом с найденным местом
                x0, y0 = max(2 * x - 6, 0), max(2 * y - 6, 0)
                roi = self.img[y0:y0 + full.shape[0] + 12, x0:x0 + full.shape[1] + 12]
                if roi.shape[0] < full.shape[0] or roi.shape[1] < full.shape[1]:
                    continue
                _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(roi, full, cv2.TM_CCOEFF_NORMED))
                if score >= (0.8 if name.startswith("close") else 0.84):
                    if score >= 0.93:
                        self.k, self.locked = k, True
                    return x0 + x + full.shape[1] // 2, y0 + y + full.shape[0] // 2
        return None

    def tap(self, pos, pause=0.5, exact=False):
        x, y = pos
        if self.human:
            if not exact and random.random() < 0.05:  # мисклик: чуть мимо, потом как надо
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
        self.errors += 1
        self.log(f"ОШИБКА: {why}")
        try:
            os.makedirs(ERR_DIR, exist_ok=True)
            with open(os.path.join(ERR_DIR, time.strftime("%m%d_%H%M%S.png")), "wb") as f:
                f.write(self.png)
            for old in sorted(os.listdir(ERR_DIR))[:-15]:
                os.remove(os.path.join(ERR_DIR, old))
        except OSError:
            pass

    def shot(self, tag):
        try:
            os.makedirs(ERR_DIR, exist_ok=True)
            with open(os.path.join(ERR_DIR, time.strftime(f"%m%d_%H%M%S_{tag}.png")), "wb") as out:
                out.write(self.png)
        except OSError:
            pass

    def bright(self, name, p):
        """Кнопка не затемнена окном поверх неё."""
        t = self.template(name)
        h, w = int(t.shape[0] * self.k), int(t.shape[1] * self.k)
        x, y = int(p[0] - w / 2), int(p[1] - h / 2)
        roi = self.img[max(y, 0):y + h, max(x, 0):x + w]
        return roi.size > 0 and roi.mean() > 0.75 * t.mean()

    def forward(self):
        """Жёлтая кнопка «Вперед» в сюжетном окне."""
        ref = np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(FORWARD_WORD)), np.uint8))
        ref = cv2.GaussianBlur(ref.reshape(24, 96).astype(np.float32) * 255, (0, 0), 1)
        hsv = cv2.cvtColor(self.img, cv2.COLOR_BGR2HSV)
        yellow = cv2.inRange(hsv, (8, 110, 110), (35, 255, 255))
        yellow = cv2.morphologyEx(yellow, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        for c in cv2.findContours(yellow, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0]:
            x, y, w, h = cv2.boundingRect(c)
            if not (140 <= w <= 270 and 45 <= h <= 110 and abs(x + w / 2 - 430) < 70):
                continue
            # берём только белые буквы и приводим слово к одному размеру
            part = hsv[y + h // 8:y + h - h // 8, x + w // 12:x + w - w // 12]
            white = ((part[..., 1] < 140) & (part[..., 2] > 150)).astype(np.uint8)
            _, lab, st, _ = cv2.connectedComponentsWithStats(white)
            ids = [i for i in range(1, len(st)) if st[i][cv2.CC_STAT_HEIGHT] >= h * 0.15]
            if not ids:
                continue
            word = np.isin(lab, ids).astype(np.uint8) * 255
            wx, wy, ww, wh = cv2.boundingRect(cv2.findNonZero(word))
            word = cv2.resize(word[wy:wy + wh, wx:wx + ww], (96, 24), interpolation=cv2.INTER_AREA)
            word = cv2.GaussianBlur(word.astype(np.float32), (0, 0), 1)
            word = cv2.copyMakeBorder(word, 3, 3, 3, 3, cv2.BORDER_CONSTANT)
            if cv2.matchTemplate(word, ref, cv2.TM_CCOEFF_NORMED).max() > 0.68:
                return x + w // 2, y + h // 2
        return None

    def popup(self, afk=False):
        """Закрывает всплывающее окно, если оно есть."""
        if self.find("afk_title"):
            if not self.afk_got:
                self.log("АФК-прибыль получена")
            self.afk_got = True
            try:  # уровень героя с окна АФК
                with open(self.path + "_lvl.png", "wb") as out:
                    out.write(cv2.imencode(".png", self.img[740:830, 160:720])[1].tobytes())
            except Exception:
                pass
            self.tap((430, int(self.img.shape[0] * 0.23)))
        elif p := self.find("confirm"):
            self.tap(p, 3)
        elif p := self.find("take"):
            self.tap(p if self.collect else (p[0] - 407, p[1]))  # при входе отказываемся
        elif p := self.forward():
            self.log("Жму «Вперед»")
            self.tap(p, 3, exact=True)
        elif p := self.find("close1", "close2", "close3"):
            self.log("Закрываю окно")
            self.tap(p)
        else:
            return False
        return True

    def login(self, afk=False):
        end, calm, unknown, tries, seen = time.time() + 240, 0, 0, 0, ""

        def say(s):
            nonlocal seen
            if s != seen:
                seen = s
                self.log(f"Вижу: {s}")

        while time.time() < end:
            self.grab()
            p = self.find("server")
            if p and self.bright("server", p):  # плашка сервера не под окном
                say("экран входа")
                tries += 1
                if tries % 2:
                    self.tap((p[0] - 119 * self.k, p[1] + 141 * self.k), 2.5, exact=True)
                else:
                    self.tap((430, int(self.img.shape[0] * 0.897)), 2.5, exact=True)
                calm = 0
            elif self.popup():
                say("окно, закрываю")
                calm = 0
            elif self.find("konoha", "battle", "battle2"):
                say("главный экран")
                calm += 1
                if calm >= 2:
                    return True
                self.sleep(0.5)
            else:
                say("незнакомый экран")
                calm, unknown = 0, unknown + 1
                if unknown % 3 == 0:
                    self.tap((430, int(self.img.shape[0] * 0.897)), 2, exact=True)
                self.sleep(1.5)
        self.save_error("не дождался главного экрана игры")
        return False

    def go(self, tab, marker, afk):
        """Переходит на вкладку нижнего меню и ждёт нужную кнопку."""
        for _ in range(10):
            self.grab()
            if self.popup(afk):
                continue
            if p := self.find(*marker.split("|")):
                return p
            if p := self.find("back") or self.find(*tab.split("|")):
                self.tap(p, 1.2)
            else:
                self.sleep(2)
        self.save_error(f"не нашёл на экране: {marker}")
        return None

    def mail(self, afk):
        if not (p := self.go("konoha", "mail", afk)):
            return
        self.tap(p, 0.5)
        p = None
        for _ in range(6):
            self.grab()
            if p := self.find("take_all"):
                break
            self.sleep(0.4)
        if not p:
            self.save_error("почта не открылась")
            return "ошибка"
        self.tap((p[0], p[1] - 22), 1.5, exact=True)
        self.tap((430, int(self.img.shape[0] * 0.12)))  # закрыть список полученного
        self.grab()
        self.popup(afk)
        self.grab()
        if p := self.find("back"):
            self.tap(p)
        return "забрана"

    def afk(self):
        """АФК-прибыль: только через сундук на вкладке «Битва»."""
        if not self.go("battle|battle2", "afk_bar|boss", False):
            return "ошибка"
        if not (p := self.find("afk_bar")):
            return "нечего забирать (плашки АФК нет)"  # плашка появляется, когда накопилось достаточно
        self.collect = True
        try:
            self.tap((p[0] + 296, p[1] - 160), 1.2)
            for _ in range(4):
                self.grab()
                if not self.popup():
                    break
        finally:
            self.collect = False
        return "забрана" if self.afk_got else "нечего забирать"

    def story(self, afk):
        if not self.go("battle|battle2", "afk_bar|boss", afk):
            return "ошибка"
        fights = fails = idle = miss = 0
        end = time.time() + 1800
        while time.time() < end:
            self.grab()
            if p := self.find("confirm"):
                self.tap(p, 4, exact=True)
                fails = idle = 0
            elif fights >= MAX_FIGHTS:
                break
            elif p := self.forward():
                self.log("Жму «Вперед»")
                self.tap(p, 3, exact=True)
                fails = idle = miss = 0
            elif p := self.find("fight"):  # раньше popup: у меню отряда тоже есть крестик
                self.tap(p, 3)
                fights, fails, idle = fights + 1, 0, 0
                self.log(f"Бой {fights}")
            elif self.find("in_battle"):
                idle = 0
                self.sleep(3)
            elif self.popup(afk):
                continue
            elif (p := self.find("boss")) and fails < 2:
                fails, miss = fails + 1, 0
                self.tap(p, 2.5)
            elif not p and fails < 2 and (bar := self.find("afk_bar")):
                fails += 1  # кнопку не узнали, но жмём по её месту и смотрим, откроется ли меню боя
                self.log("Кнопка «Босс» не узнана, жму по её месту")
                self.tap((bar[0] + 337 * self.k, bar[1] + 78 * self.k), 2.5)
            elif p or self.find("afk_bar"):
                miss += 1
                if miss < 4:
                    self.sleep(1.5)
                    continue
                self.shot("story_unavailable")
                return f"недоступна (кнопка «Босс» не найдена или не нажимается), скрин в отчёте, боёв: {fights}"
            else:  # экран наград или что-то незнакомое
                idle += 1
                if idle > 20:
                    self.save_error("незнакомый экран в сюжетке")
                    break
                if idle % 4 == 0:
                    self.tap((430, int(self.img.shape[0] * 0.23)))
                self.sleep(2)
        return f"доступна, боёв: {fights}"

    def orange(self, x, y):
        """Есть ли в этом месте жёлто-оранжевая кнопка."""
        roi = self.img[max(y - 20, 0):y + 20, max(x - 80, 0):x + 80]
        if roi.size == 0:
            return False
        h, s, v = cv2.split(cv2.cvtColor(roi, cv2.COLOR_BGR2HSV))
        return float(((h >= 8) & (h <= 35) & (s > 120) & (v > 150)).mean()) > 0.5

    def guild(self, level):
        if not self.go("konoha", "mail", False):
            return "ошибка"
        if not (p := self.find("guild")):
            self.save_error("не нашёл вкладку Гильдия")
            return "ошибка"
        self.tap(p, 4)
        self.tap((494, self.img.shape[0] - 685), 3, exact=True)  # «Вклад в Гильдию»
        self.grab()
        x = self.find("close1", "close2", "close3")
        buttons = [(x[0] - 124, x[1] + dy) for dy in (313, 537, 763)] if x else []
        # тратим валюту только если на своих местах все три кнопки
        if not buttons or not all(self.orange(*b) for b in buttons):
            self.save_error("окно вклада не узнано или вклад уже сделан")
            result = "не сделан"
        else:
            index = {"low": 0, "mid": 1, "high": 2}.get(level, 0)
            self.tap(buttons[index], 3, exact=True)
            self.tap((430, int(self.img.shape[0] * 0.08)))
            result = "нажат: " + ("серебро", "100 золота", "300 золота")[index]
        self.grab()
        if x := self.find("close1", "close2", "close3"):
            self.tap(x)
        self.go("konoha", "mail", False)
        return result

    # ─── функции, где кнопки ищутся по картинкам ───
    def press(self, *names, timeout=8, pause=1.5):
        end = time.time() + timeout
        while True:
            self.grab()
            if p := self.find(*["x_" + n for n in names]):
                self.tap(p, pause, exact=True)
                return True
            if time.time() >= end:
                return False
            self.sleep(0.7)

    def need(self, *names, **kw):
        if not self.press(*names, **kw):
            raise RuntimeError("не найдена кнопка: " + "/".join(names))

    def find_all(self, name):
        t = cv2.resize(self.template(name), None, fx=self.k, fy=self.k)
        res = cv2.matchTemplate(self.img, t, cv2.TM_CCOEFF_NORMED)
        found = []
        for y, x in zip(*np.where(res >= 0.84)):
            p = (int(x) + t.shape[1] // 2, int(y) + t.shape[0] // 2)
            if all(abs(p[1] - q[1]) > 20 for q in found):
                found.append(p)
        return found

    def finished(self):
        if not ocr_ready():
            return False
        self.grab()
        return any("заверш" in w[0].lower() for row in text_rows(self.img) for w in row)

    def home(self):
        if not self.go("konoha", "mail", False):
            raise RuntimeError("не удалось вернуться в Коноху")

    def territory(self):
        start, battles, misses = time.time(), 0, 0
        while time.time() - start < 36000 and misses < 3:
            self.home()
            self.need("nav_trial")
            self.need("territory")
            self.press("start", timeout=4)
            self.press("ok", timeout=2)
            if self.finished():
                break
            if self.press("battle"):
                battles, misses = battles + 1, 0
                self.log(f"Территория: бой {battles}")
                self.sleep(10)
                if self.finished():
                    break
            else:
                misses += 1
                self.save_error("не появилась кнопка «В бой»")
        took = int(time.time() - start)
        self.home()
        return f"боёв: {battles}, заняло {took // 60} мин {took % 60} сек"

    def quests(self):
        self.home()
        self.need("nav_trial")
        self.need("quest")
        done = 0
        for tab in ("silver", "silver", "gear", "scrolls"):
            if not self.press("tab_" + tab, timeout=4) and tab != "silver":
                self.log(f"Квест {tab}: недоступен")
                continue
            if self.press("raid", timeout=4, pause=3):
                self.press("ok", timeout=4)
                done += 1
        self.home()
        return f"выполнено: {done}"

    def wanted(self, y, rewards):
        box = self.img[y + 14:y + 52, 100:200]
        if box.size == 0:
            return False
        if 60 in rewards:
            t = self.template("x_r60")
            if box.shape[0] >= t.shape[0] and cv2.matchTemplate(box, t, cv2.TM_CCOEFF_NORMED).max() > 0.85:
                return True
        if not ocr_ready():
            return False
        numbers = re.findall(r"\d+", " ".join(w[0] for r in text_rows(box, 4) for w in r))
        return any(int(n) in rewards for n in numbers)

    def recruit(self, rewards):
        if not self.go("battle|battle2", "afk_bar|boss", False):
            raise RuntimeError("не открылась вкладка «Битва»")
        self.need("recruit")
        taken = refreshes = 0
        while refreshes <= 30 and taken < 100:
            self.grab()
            chosen = next((p for p in self.find_all("x_accept") if self.wanted(p[1], rewards)), None)
            if chosen:
                self.tap(chosen, 1.5, exact=True)
                self.need("auto")
                self.need("send")
                self.grab()
                if self.find("x_send"):  # окно не закрылось: донесения закончились
                    break
                taken += 1
            elif self.press("refresh", timeout=4):
                self.press("ok", "synth_yes", timeout=2)
                refreshes += 1
            else:
                raise RuntimeError("не найдена кнопка «Обновить»")
        self.home()
        return f"взято заданий: {taken}, обновлений: {refreshes}"

    def synth(self):
        self.home()
        self.grab()
        hits = find_text(text_rows(self.img), "Мастерская") if ocr_ready() else []
        if not hits:
            raise RuntimeError("не найдена «Мастерская»")
        self.tap((int(hits[-1][0]), int(hits[-1][1])), 2, exact=True)
        made = scrolls = 0
        for category in ("weapon", "cloth", "helmet", "boots"):
            self.press("cat_" + category, timeout=3)
            if self.press("synth_click", timeout=3) and self.press("synth_yes", "ok", timeout=3, pause=2.5):
                made += 1
                self.grab()
                self.popup()
        if self.press("tab_make", timeout=4):
            while scrolls < 100 and self.press("add", timeout=3) and self.press("synth", timeout=3, pause=2):
                self.grab()
                if not (p := self.find("x_congrats")):
                    break
                self.tap((430, p[1] + 540), 1, exact=True)
                scrolls += 1
        self.home()
        return f"снаряжение: {made}, свитки: {scrolls}"

    def snapshot(self, path):
        """Картинка с ником, силой, валютой и главой."""
        self.grab()
        parts = [self.img[60:125, 120:860]]
        if self.go("battle|battle2", "afk_bar|boss", False):
            ch = self.img[190:250, 540:790]
            parts.append(cv2.copyMakeBorder(ch, 0, 0, 0, 740 - ch.shape[1], cv2.BORDER_CONSTANT))
        with open(path, "wb") as out:
            out.write(cv2.imencode(".png", np.vstack(parts))[1].tobytes())


def info_path(name):
    safe = "".join(ch if ch.isalnum() else "_" for ch in name)
    return os.path.join(config.BASE_DIR, "info", safe)


def farm_account(serial, log=print, stop_check=lambda: False, features=None):
    if cv2 is None:
        log("ОШИБКА: этот exe старый, скачай новый из GitHub Actions")
        return
    f = {**FEATURES, **(features or {})}
    bot = Bot(serial, log, stop_check, f["human"])
    lines, start = [], time.time()
    path = info_path(f.get("name", "account"))
    bot.path = path
    os.makedirs(os.path.dirname(path), exist_ok=True)

    def run(title, func):
        t, errors = time.time(), bot.errors
        try:
            result = func() or "готово"
        except Stop:
            raise
        except Exception as e:
            import traceback
            write_log(traceback.format_exc())
            bot.save_error(str(e))
            result = "ошибка"
        if bot.errors > errors:
            result += " (есть ошибка, скрин в отчёте)"
        lines.append(f"{title}: {result} — {int(time.time() - t)} сек")
        log(lines[-1])

    try:
        if bot.login():
            run("Анализ аккаунта", lambda: bot.snapshot(path + ".png"))
            if f["afk"]:
                run("АФК-прибыль", bot.afk)
            if f["mail"]:
                run("Почта", lambda: bot.mail(f["afk"]))
            if f["guild"]:
                run("Вклад в гильдию", lambda: bot.guild(f["guild_level"]))
            if f["story"]:
                run("Сюжетка", lambda: bot.story(f["afk"]))
            extra = [("quests", "Квесты", bot.quests),
                     ("recruit", "Рекрут", lambda: bot.recruit(f["rewards"])),
                     ("synth", "Синтез", bot.synth),
                     ("territory", "Территория испытаний", bot.territory)]
            for key, title, func in extra:
                if f[key]:
                    ocr_ready()
                    run(title, func)
        else:
            lines.append("Вход в игру: не получилось")
    except Stop:
        lines.append("Остановлено")
    except Exception as e:
        bot.save_error(str(e))
        lines.append(f"Ошибка: {e}")
    lines.append(f"Всего: {int(time.time() - start)} сек, {time.strftime('%d.%m %H:%M')}")
    with open(path + ".txt", "w", encoding="utf-8") as out:
        out.write("\n".join(lines))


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
        info = os.path.join(config.BASE_DIR, "info")
        if os.path.isdir(info):
            for n in os.listdir(info):
                z.write(os.path.join(info, n), "info/" + n)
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
