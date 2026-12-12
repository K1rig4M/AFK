"""
Работа с BlueStacks 5 через HD-Adb.exe.

Главная идея: имена и порты инстансов берём НЕ из головы, а из
C:\\ProgramData\\BlueStacks_nxt\\bluestacks.conf, где лежат строки вида
    bst.instance.Pie64_5.display_name="BlueStacks App Player 6"
    bst.instance.Pie64_5.status.adb_port="5615"
Для --instance нужно внутреннее имя (Pie64_5), а порт меняется —
поэтому перечитываем его при каждом запуске.
"""
import os
import re
import subprocess
import threading
import time

from config import (ADB_PATH, PLAYER_PATH, BS_CONF, GAME_PACKAGE, IS_WINDOWS,
                    BOOT_TIMEOUT, LAUNCH_STAGGER, HOME_TIMEOUT, GAME_START_TIMEOUT)

# Без этого флага собранный --windowed exe мигает чёрным окном cmd на каждый вызов adb
_NO_WINDOW = 0x08000000 if IS_WINDOWS else 0
_launch_lock = threading.Lock()
_last_launch = [0.0]


# ───────────────────────── инстансы из bluestacks.conf ─────────────────────────

_CONF_RE = re.compile(r'^bst\.instance\.([^.]+)\.(display_name|status\.adb_port|adb_port)="(.*)"\s*$')


def list_instances():
    """[{'name': 'Pie64_5', 'display': 'BlueStacks App Player 6', 'port': 5615}, ...]"""
    data = {}
    try:
        with open(BS_CONF, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                m = _CONF_RE.match(line.strip())
                if not m:
                    continue
                name, key, val = m.groups()
                d = data.setdefault(name, {"name": name, "display": name, "port": 0})
                if key == "display_name" and val:
                    d["display"] = val
                elif val.isdigit():
                    # status.adb_port — актуальный порт, он важнее adb_port
                    if key == "status.adb_port" or not d["port"]:
                        d["port"] = int(val)
    except OSError:
        return []
    return sorted(data.values(), key=lambda d: d["name"])


def resolve_instance(value: str):
    """Принимает внутреннее имя (Pie64_5) ИЛИ имя из менеджера (BlueStacks App Player 6)."""
    value = (value or "").strip()
    insts = list_instances()
    for d in insts:
        if d["name"].lower() == value.lower():
            return d
    for d in insts:
        if d["display"].lower() == value.lower():
            return d
    return None


def current_port(instance_name: str, fallback: int = 0) -> int:
    d = resolve_instance(instance_name)
    return d["port"] if d and d["port"] else fallback


# ───────────────────────────────── ADB ─────────────────────────────────

def _run(args, timeout=15):
    try:
        r = subprocess.run([ADB_PATH] + list(args), capture_output=True, text=True,
                           encoding="utf-8", errors="ignore",
                           timeout=timeout, creationflags=_NO_WINDOW)
        return r.returncode == 0, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return False, "ADB timeout"
    except FileNotFoundError:
        return False, f"ADB не найден: {ADB_PATH}"


def adb(serial: str, *args, timeout=15):
    return _run(["-s", serial] + list(args), timeout=timeout)


def shell(serial: str, cmd: str, timeout=15):
    """Одна строка в adb shell — пайпы (|) работают на стороне Android."""
    ok, out = adb(serial, "shell", cmd, timeout=timeout)
    return ok, out.strip()


def devices():
    """{'emulator-5554': 'device', '127.0.0.1:5615': 'offline', ...}"""
    ok, out = _run(["devices"], timeout=10)
    res = {}
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2:
            res[parts[0]] = parts[1]
    return res


def find_serial(port: int):
    """
    Первый инстанс виден как emulator-5554 (порт 5555 = 5554+1),
    остальные — только после `connect 127.0.0.1:ПОРТ`.
    Возвращает серийник в статусе 'device' или None.
    """
    candidates = [f"127.0.0.1:{port}", f"emulator-{port - 1}"]
    devs = devices()
    for s in candidates:
        if devs.get(s) == "device":
            return s
    if devs.get(candidates[0]) == "offline":
        _run(["disconnect", candidates[0]], timeout=5)
    _run(["connect", candidates[0]], timeout=8)
    devs = devices()
    for s in candidates:
        if devs.get(s) == "device":
            return s
    return None


def is_booted(serial: str) -> bool:
    ok, out = shell(serial, "getprop sys.boot_completed", timeout=5)
    return ok and out.strip() == "1"


# ───────────────────────────── запуск окна ─────────────────────────────

def launch_bluestacks(instance_name: str, log=print):
    """Открывает окно нужного инстанса. Возвращает (ok, msg, внутреннее_имя)."""
    if not os.path.exists(PLAYER_PATH):
        return False, f"BlueStacks не найден: {PLAYER_PATH}", None

    d = resolve_instance(instance_name)
    if d is None:
        names = ", ".join(f'{i["display"]} = {i["name"]}' for i in list_instances()) or "список пуст"
        return False, (f'Инстанс "{instance_name}" не найден в {BS_CONF}. '
                       f"Доступны: {names}"), None

    with _launch_lock:  # окна стартуют по очереди, с паузой
        wait = LAUNCH_STAGGER - (time.time() - _last_launch[0])
        if wait > 0:
            time.sleep(wait)
        try:
            subprocess.Popen([PLAYER_PATH, "--instance", d["name"]],
                             creationflags=_NO_WINDOW, close_fds=True)
        except Exception as e:
            return False, str(e), None
        _last_launch[0] = time.time()
    return True, f'Окно "{d["display"]}" ({d["name"]}) запускается', d["name"]


def wait_for_device(instance_name: str, fallback_port: int = 0,
                    max_wait: int = BOOT_TIMEOUT, log=print, stop_check=lambda: False):
    """
    Ждём: порт известен → adb видит устройство как 'device' → sys.boot_completed=1.
    Порт перечитываем из conf на каждой итерации: при старте BlueStacks может его сменить.
    Возвращает серийник или None.
    """
    start = time.time()
    last_port = None
    while time.time() - start < max_wait:
        if stop_check():
            return None
        port = current_port(instance_name, fallback_port)
        if port and port != last_port:
            log(f"Порт ADB: {port}")
            last_port = port
        if port:
            serial = find_serial(port)
            if serial and is_booted(serial):
                return serial
        time.sleep(3)
    return None


# ───────────────────────────── главный экран и игра ─────────────────────────────

def _focus(serial):
    ok, out = shell(serial, "dumpsys window | grep -E 'mCurrentFocus|mFocusedApp'", timeout=8)
    return out


def _home_package(serial):
    ok, out = shell(serial, "cmd package resolve-activity --brief "
                            "-a android.intent.action.MAIN -c android.intent.category.HOME", timeout=8)
    lines = [l for l in out.splitlines() if "/" in l]
    return lines[-1].split("/")[0].strip() if lines else ""


def go_home(serial, log=print):
    """BlueStacks после старта открывает App Center — жмём HOME, пока не увидим лаунчер."""
    home_pkg = _home_package(serial)
    start = time.time()
    while time.time() - start < HOME_TIMEOUT:
        shell(serial, "input keyevent 3", timeout=5)
        time.sleep(2)
        focus = _focus(serial).lower()
        if (home_pkg and home_pkg.lower() in focus) or "launcher" in focus:
            return True
    log("Лаунчер не подтвердился, пробую запустить игру всё равно")
    return False


# игра -> (название, часть имени пакета; точное имя ищется среди установленных)
GAMES = {"shadowspeak": ("Тени Пика", GAME_PACKAGE),
         "rushofshadows": ("Rush of Shadows", "rushofshadows")}


def resolve_package(serial, game):
    key = GAMES.get(game, GAMES["shadowspeak"])[1]
    ok, out = shell(serial, "pm list packages", timeout=20)
    for line in out.splitlines():
        name = line.strip().removeprefix("package:")
        if key in name:
            return name
    return key


def game_pid(serial, pkg=GAME_PACKAGE):
    ok, out = shell(serial, f"pidof {pkg}", timeout=5)
    pids = out.split()
    return pids[0] if pids and pids[0].isdigit() else None


def launch_game(serial, log=print, game="shadowspeak"):
    pkg = resolve_package(serial, game)
    log(f"Игра: {GAMES.get(game, GAMES['shadowspeak'])[0]} ({pkg})")
    if game_pid(serial, pkg):
        return True, "Игра уже запущена"
    go_home(serial, log)
    for attempt in range(2):
        ok, out = shell(serial, f"monkey -p {pkg} -c android.intent.category.LAUNCHER 1", timeout=20)
        if "No activities found" in out:
            return False, f"Игра {pkg} не установлена в этом окне"
        start = time.time()
        while time.time() - start < GAME_START_TIMEOUT / 2:
            if game_pid(serial, pkg):
                return True, "Игра запущена"
            time.sleep(0.5)
        log("Игра не стартовала, повтор...")
    return False, "Игра не запустилась"


def start_account(instance_name: str, fallback_port: int = 0,
                  log=print, stop_check=lambda: False, game="shadowspeak"):
    """Полный цикл для одного аккаунта. Возвращает (ok, msg, serial)."""
    ok, msg, internal = launch_bluestacks(instance_name, log)
    log(msg)
    if not ok:
        return False, msg, None

    log("Жду загрузку Android...")
    serial = wait_for_device(internal, fallback_port, log=log, stop_check=stop_check)
    if not serial:
        return False, (f"Устройство не загрузилось за {BOOT_TIMEOUT} с. "
                       "Проверь, что в настройках этого окна включён ADB."), None
    log(f"Подключено: {serial}")
    time.sleep(1)  # даём App Center дорисоваться, иначе HOME иногда съедается
    ok, msg = launch_game(serial, log, game)
    return ok, msg, serial


def is_game_running(serial: str):
    return game_pid(serial) is not None
