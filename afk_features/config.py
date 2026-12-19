import copy
import json
import os

REF_W, REF_H = 860, 1920
CONFIG_PATH = "afk_features_config.json"

_PTS = {
    "nav_konoha": (60, 1890), "nav_shinobi": (180, 1890), "nav_bag": (300, 1890),
    "nav_fight": (430, 1890), "nav_trial": (565, 1890), "nav_guild": (680, 1890),
    "nav_equip": (800, 1890),
    "trial_quest": (420, 630), "trial_territory": (420, 1250),
    "territory_start": (430, 1523),
    "territory_cancel": (225, 1152), "territory_confirm": (632, 1152),
    "battle_go": (430, 1593),
    "qtab_silver": (100, 1480), "qtab_exp": (267, 1480), "qtab_shinobi": (434, 1480),
    "qtab_gear": (600, 1480), "qtab_scrolls": (770, 1480),
    "quest_raid_bottom": (430, 1293), "quest_result_ok": (430, 1203),
    "recruit_open": (60, 1500), "recruit_refresh": (430, 1420),
    "recruit_accept_0": (686, 797), "recruit_accept_1": (686, 1010),
    "recruit_accept_2": (686, 1224),
    "task_auto": (270, 1445), "task_send": (592, 1445),
    "workshop_tab_forge": (348, 1538), "workshop_tab_scrolls": (513, 1538),
    "synth_icon": (748, 420),
    "cat_weapon": (153, 1025), "cat_cloth": (340, 1025),
    "cat_helmet": (527, 1025), "cat_boots": (713, 1025),
    "synth_click": (567, 842), "synth_confirm": (650, 1200), "synth_cancel": (215, 1200),
    "scroll_add": (233, 1358), "scroll_synth": (630, 1358),
    "dismiss": (430, 1700),
    "swipe_a": (430, 1150), "swipe_b": (430, 800),
}

DEFAULTS = {
    "adb_path": r"C:\Program Files\BlueStacks_nxt\HD-Adb.exe",
    "player_path": r"C:\Program Files\BlueStacks_nxt\HD-Player.exe",
    "serial": "127.0.0.1:5555",
    "package": "com.palmjoytech.shadowspeak",
    "tesseract_path": r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    "jitter_px": 4,
    "points": {k: [round(x / REF_W, 4), round(y / REF_H, 4)] for k, (x, y) in _PTS.items()},
    "boxes": {
        "balance": [25, 1532, 120, 1562],
        "reward": [120, 816, 178, 846],
        "cost": [675, 712, 775, 750],
        "card_step": 213.5,
        "territory_popup": [60, 700, 800, 1050],
        "toast": [0, 300, 860, 1500],
    },
    "dialog_pairs": [
        ["territory_cancel", "territory_confirm"],
        ["synth_cancel", "synth_confirm"],
    ],
    "run_order": ["quests", "recruit", "synth", "territory"],
    "territory": {
        "battle_wait": 10, "menu_wait": 1.5, "start_wait": 1.5,
        "max_battles": 2000, "max_minutes": 600, "max_fail": 3,
    },
    "quests": {
        "sequence": ["silver", "silver", "gear", "scrolls"],
        "row_y": [730, 880, 1030, 1178],
        "row_button_x": 686,
        "allow_paid": False,
        "use_bottom_raid": True, "swipe_to_bottom": True, "wait": 3.0,
    },
    "recruit": {
        "allowed_rewards": [60, 120, 300, 600],
        "event_mode": False, "cost_normal": 2000, "cost_event": 1800,
        "max_refreshes": 30, "max_take": 100, "refresh_wait": 1.2,
    },
    "synth": {
        "path": ["nav_equip"],
        "equipment": True, "scrolls": True,
        "categories": ["weapon", "cloth", "helmet", "boots"],
        "max_scroll_iters": 200, "scroll_wait": 1.5,
    },
    "splash": {"style": "random", "auto_ms": 3200},
}


def _merge(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict):
            _merge(a[k], v)
        else:
            a[k] = v
    return a


def load(path=CONFIG_PATH):
    cfg = copy.deepcopy(DEFAULTS)
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                _merge(cfg, json.load(f))
        except Exception:
            pass
    return cfg


def save(cfg, path=CONFIG_PATH):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
