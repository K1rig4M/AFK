import json
import os
from config import ACCOUNTS_FILE

# Аккаунт: {"name", "instance" (внутреннее имя, напр. Pie64_5), "port" (запасной, 0 = авто), "battles"}
# Ключ — имя аккаунта: порты в BlueStacks плавают, на них опираться нельзя.


def load_accounts():
    if not os.path.exists(ACCOUNTS_FILE):
        return []
    with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except Exception:
            return []


def save_accounts(accounts):
    with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
        json.dump(accounts, f, ensure_ascii=False, indent=2)


def add_account(name, port, instance):
    accounts = load_accounts()
    if any(a["name"] == name for a in accounts):
        return False, "Аккаунт с таким именем уже есть"
    if any(a.get("instance") == instance for a in accounts):
        return False, "Это окно BlueStacks уже привязано к другому аккаунту"
    accounts.append({"name": name, "port": port, "instance": instance, "battles": 0})
    save_accounts(accounts)
    return True, "OK"


def update_account(name, **fields):
    accounts = load_accounts()
    for a in accounts:
        if a["name"] == name:
            a.update(fields)
    save_accounts(accounts)


def remove_account(name):
    save_accounts([a for a in load_accounts() if a["name"] != name])
