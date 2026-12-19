import hashlib
import json
import os
import time
from datetime import datetime

from . import ocr
from .device import Device, Stopped, is_blue, is_gold, is_orange

STATS_PATH = "afk_stats.json"


def record_stat(entry):
    data = []
    if os.path.exists(STATS_PATH):
        try:
            data = json.load(open(STATS_PATH, encoding="utf-8"))
        except Exception:
            data = []
    entry["time"] = datetime.now().isoformat(timespec="seconds")
    data.append(entry)
    json.dump(data, open(STATS_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


class Bot:
    def __init__(self, cfg, log=print, stop=None):
        self.cfg, self.log = cfg, log
        self.d = Device(cfg, log, stop)
        ocr.configure(cfg.get("tesseract_path"))

    def home(self):
        self.d.tap("nav_konoha", 1.5)

    def confirm_any(self, img=None):
        img = img or self.d.shot()
        for cancel, ok in self.cfg["dialog_pairs"]:
            if is_orange(self.d.rgb(img, cancel)) and is_orange(self.d.rgb(img, ok)):
                self.log("Диалог подтверждения -> Подтвердить")
                self.d.tap(ok, 1.2)
                return True
        return False

    def _shift_box(self, key, i):
        b = list(self.cfg["boxes"][key])
        dy = self.cfg["boxes"]["card_step"] * i
        return [b[0], b[1] + dy, b[2], b[3] + dy]

    # 1. Территория испытаний
    def _territory_finished(self, img):
        t = ocr.text(img, self.cfg["boxes"]["territory_popup"]).lower()
        return "заверш" in t

    def territory(self):
        c, d = self.cfg["territory"], self.d
        t0, battles, fails = time.time(), 0, 0
        self.log("▶ Территория испытаний: старт")

        def finish(reason):
            sec = int(time.time() - t0)
            self.log(f"✔ Территория: {reason}. Боёв: {battles}, "
                     f"время: {sec // 3600}ч {sec % 3600 // 60}м {sec % 60}с")
            record_stat({"task": "territory", "battles": battles,
                         "seconds": sec, "reason": reason})
            if reason == "завершилось":
                d.tap("territory_confirm", 1.0)
            self.home()

        while True:
            d.check()
            if battles >= c["max_battles"] or (time.time() - t0) / 60 >= c["max_minutes"]:
                return finish("достигнут лимит")
            d.tap("nav_trial", c["menu_wait"])
            d.tap("trial_territory", c["menu_wait"])
            d.tap("territory_start", c["start_wait"])
            img = d.shot()
            if self._territory_finished(img):
                return finish("завершилось")
            if self.confirm_any(img):
                d.sleep(c["start_wait"])
                img = d.shot()
                if self._territory_finished(img):
                    return finish("завершилось")
            if is_orange(d.rgb(img, "battle_go")):
                fails = 0
                d.tap("battle_go", 0.5)
                battles += 1
                d.sleep(c["battle_wait"])
                img = d.shot()
                if self._territory_finished(img):
                    return finish("завершилось")
                self.log(f"Территория: бой #{battles}")
            else:
                fails += 1
                self.log(f"Экран «В бой» не найден ({fails}/{c['max_fail']})")
                if fails >= c["max_fail"]:
                    return finish("нет боя (вероятно, завершилось)")
            d.tap("nav_konoha", c["menu_wait"])

    # 2. Квесты
    def _row_state(self, img, y):
        x = self.cfg["quests"]["row_button_x"]
        pts = [(x - 66, y - 20), (x + 66, y - 20), (x - 66, y + 20), (x + 66, y + 20)]
        blue = sum(is_blue(self.d.rgb_ref(img, px, py)) for px, py in pts) >= 3
        gold = any(is_gold(self.d.rgb_ref(img, x - 56 + dx, y + dy))
                   for dx in (0, 6, 12) for dy in (-6, 0, 6))
        return blue, gold

    def _quest_action(self, tab):
        q, d = self.cfg["quests"], self.d
        if q["swipe_to_bottom"]:
            d.swipe("swipe_a", "swipe_b")
        img = d.shot()
        for y in reversed(q["row_y"]):
            blue, gold = self._row_state(img, y)
            if not blue:
                continue
            if gold and not q["allow_paid"]:
                self.log(f"Квест «{tab}»: кнопка платная — пропуск (allow_paid=false)")
                continue
            self.log(f"Квест «{tab}»: жму нижнюю доступную кнопку (y={y})")
            d.tap((q["row_button_x"] / 860, y / 1920), q["wait"])
            for _ in range(4):
                if is_orange(d.rgb(d.shot(), "quest_result_ok")):
                    d.tap("quest_result_ok", 1.0)
                    break
                d.sleep(1.0)
            return True
        if q["use_bottom_raid"] and is_orange(d.rgb(img, "quest_raid_bottom")):
            self.log(f"Квест «{tab}»: нижняя кнопка «Рейд»")
            d.tap("quest_raid_bottom", q["wait"])
            self.confirm_any()
            return True
        self.log(f"Квест «{tab}»: недоступен (уровень/нет попыток) — пропуск")
        return False

    def quests(self):
        self.log("▶ Квесты: старт")
        d = self.d
        d.tap("nav_trial", 1.5)
        d.tap("trial_quest", 1.5)
        for tab in self.cfg["quests"]["sequence"]:
            d.tap("qtab_" + tab, 1.2)
            self._quest_action(tab)
        self.home()
        self.log("✔ Квесты: готово")

    # 3. Рекрут
    def recruit(self):
        r, d, b = self.cfg["recruit"], self.d, self.cfg["boxes"]
        if not ocr.available():
            self.log("✖ Рекрут: нужен Tesseract OCR (читает награды 60/120/300/600)")
            return
        self.log("▶ Рекрут: старт")
        default_cost = r["cost_event"] if r["event_mode"] else r["cost_normal"]
        d.tap("nav_fight", 1.5)
        d.tap("recruit_open", 1.5)
        refreshes = taken = 0
        while True:
            d.check()
            img = d.shot()
            bal = ocr.read_int(img, b["balance"])
            pick = None
            for i in range(3):
                reward = ocr.read_int(img, self._shift_box("reward", i))
                cost = ocr.read_int(img, self._shift_box("cost", i)) or default_cost
                if reward in r["allowed_rewards"]:
                    pick = (i, reward, cost)
                    break
            if pick:
                i, reward, cost = pick
                if bal is not None and bal < cost:
                    self.log(f"✔ Рекрут: свитки закончились ({bal} < {cost})")
                    break
                self.log(f"Рекрут: беру задание #{i + 1} (награда {reward}, цена {cost}, свитков {bal})")
                d.tap(f"recruit_accept_{i}", 1.2)
                d.tap("task_auto", 0.8)
                d.tap("task_send", 1.2)
                taken += 1
                if taken >= r["max_take"]:
                    break
                continue
            if bal is not None and bal < default_cost:
                self.log(f"✔ Рекрут: свитков мало ({bal}) — стоп")
                break
            if refreshes >= r["max_refreshes"]:
                self.log("✔ Рекрут: лимит обновлений")
                break
            refreshes += 1
            self.log(f"Рекрут: подходящих нет — обновляю ({refreshes}/{r['max_refreshes']})")
            d.tap("recruit_refresh", 0.8)
            self.confirm_any()
            d.sleep(r["refresh_wait"])
        record_stat({"task": "recruit", "taken": taken, "refreshes": refreshes})
        self.home()

    # 4. Синтез
    def _scrolls(self):
        s, d = self.cfg["synth"], self.d
        self.log("Синтез свитков: старт")
        d.tap("workshop_tab_scrolls", 1.2)
        last, same = None, 0
        for n in range(s["max_scroll_iters"]):
            d.check()
            d.tap("scroll_add", 0.8)
            d.tap("scroll_synth", s["scroll_wait"])
            img = d.shot()
            if "нет свитков" in ocr.text(img, self.cfg["boxes"]["toast"]).lower():
                self.log("Синтез свитков: «Нет свитков» — готово")
                return
            d.tap("dismiss", 0.6)
            h = hashlib.md5(img.resize((43, 96)).tobytes()).hexdigest()
            same = same + 1 if h == last else 0
            last = h
            if same >= 2:
                self.log("Синтез свитков: экран не меняется — завершаю")
                return
        self.log("Синтез свитков: лимит итераций")

    def synth(self):
        s, d = self.cfg["synth"], self.d
        self.log("▶ Синтез: старт")
        for p in s["path"]:
            d.tap(p, 1.5)
        if s["equipment"]:
            d.tap("workshop_tab_forge", 1.2)
            d.tap("synth_icon", 1.2)
            for cat in s["categories"]:
                d.tap("cat_" + cat, 0.9)
                d.tap("synth_click", 1.0)
                if self.confirm_any():
                    d.sleep(1.5)
                    d.tap("dismiss", 0.6)
                    self.log(f"Синтез: «{cat}» готово")
                else:
                    self.log(f"Синтез: «{cat}» — нечего синтезировать")
        if s["scrolls"]:
            self._scrolls()
        self.home()
        self.log("✔ Синтез: готово")

    def run_all(self):
        for name in self.cfg["run_order"]:
            try:
                getattr(self, name)()
            except Stopped:
                raise
            except Exception as e:
                self.log(f"✖ {name}: ошибка {e!r} — иду дальше")
