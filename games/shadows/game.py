import re
import time

from core import vision
from core.bot import Bot

DEFAULTS = {
    "battle_wait": 10, "max_minutes": 600,
    "rewards": [60, 120, 300, 600], "max_refreshes": 30,
    "quest_tabs": ["Серебра", "Серебра", "Мудреца", "Свитков"],
    "allow_paid": False,
    "workshop_path": ["Коноха", "Мастерская"],
}


class Game(Bot):
    def territory(self):
        start, battles, misses = time.time(), 0, 0
        while time.time() - start < self.settings["max_minutes"] * 60:
            self.need("Испытание")
            self.need("Территория", lowest=False)
            self.click("Сначала", "Продолжить", "Начать", "Вызов")
            self.click("Подтвердить", timeout=2)
            if "заверш" in self.text(self.screen()[1]):
                break
            if self.click("В бой"):
                battles, misses = battles + 1, 0
                self.log(f"Бой #{battles}")
                self.sleep(self.settings["battle_wait"])
            else:
                misses += 1
            done = "заверш" in self.text(self.screen()[1])
            if done or misses >= 3:
                break
            self.need("Коноха")
        stats = self.storage.load("stats", [])
        stats.append({"battles": battles, "seconds": int(time.time() - start)})
        self.storage.save("stats", stats)
        self.log(f"Территория окончена: {battles} боёв, {int(time.time() - start)} с")

    def quests(self):
        self.need("Испытание")
        self.need("Квест", lowest=False)
        for tab in self.settings["quest_tabs"]:
            if not self.click(tab):
                self.log(f"{tab}: вкладка не найдена")
                continue
            rows = self.screen()[1]
            hits = sorted(vision.find(rows, "Рейд") + vision.find(rows, "Вызов"), key=lambda m: m[1])
            if not self.settings["allow_paid"]:
                hits = [h for h in hits if not re.search(r"\d", h[2])]
            if not hits:
                self.log(f"{tab}: нет доступной кнопки")
                continue
            self.device.tap(hits[-1][0], hits[-1][1])
            self.sleep(3)
            self.click("Подтвердить", timeout=3)
            self.log(f"{tab}: выполнено")

    def recruit(self):
        self.need("Коноха")
        self.click("FIGHT", "Файт", timeout=4)
        self.need("Рекрут")
        refreshes = 0
        while refreshes <= self.settings["max_refreshes"]:
            img, rows = self.screen()
            chosen = None
            for x, y, _line in vision.find(rows, "Принять"):
                top = y + img.height * 0.005
                box = (img.width * 0.08, top, img.width * 0.24, top + img.height * 0.025)
                digits = re.findall(r"\d+", " ".join(
                    w[0] for r in vision.lines(img.crop(tuple(map(int, box))), 4) for w in r))
                if any(int(n) in self.settings["rewards"] for n in digits):
                    chosen = (x, y)
                    break
            if chosen:
                self.device.tap(*chosen)
                self.sleep(1.5)
                counter = re.search(r"(\d+)\s*/\s*(\d+)", self.text(self.screen()[1]))
                if counter and int(counter[1]) < int(counter[2]):
                    self.log("Донесения закончились")
                    return
                self.need("Авто")
                self.need("Отправка")
                self.log("Задание отправлено")
            else:
                if not self.click("обновить"):
                    self.log("Кнопка «Обновить» не найдена")
                    return
                self.click("Подтвердить", timeout=2)
                refreshes += 1
        self.log("Достигнут лимит обновлений")

    def synth(self):
        for step in self.settings["workshop_path"]:
            self.need(step)
        self.click("Синтез", lowest=False)
        for category in ("Оружие", "Одежда", "Шлем", "Ботинки"):
            if self.click(category) and self.click("Синтез в клик"):
                self.click("Подтвердить", timeout=3)
                self.log(f"{category}: готово")
        self.need("свитков")
        for _ in range(100):
            if not (self.click("Добавить", timeout=3) and self.click("Синтез", timeout=3)):
                break
            if "нет свитков" in self.text(self.screen()[1]):
                break
            self.click("Нажмите", timeout=2)
        self.log("Синтез окончен")
