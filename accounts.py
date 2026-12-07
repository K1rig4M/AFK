import json
import os
from config import ACCOUNTS_FILE

def load_accounts():
    if not os.path.exists(ACCOUNTS_FILE): return []
    with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
        try: return json.load(f)
        except: return []

def save_accounts(accounts):
    with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
        json.dump(accounts, f, ensure_ascii=False, indent=2)

def add_account(name, port, instance):
    accounts = load_accounts()
    if any(a["port"] == port for a in accounts): return False, "Порт уже используется"
    accounts.append({"name": name, "port": port, "instance": instance, "battles": 0})
    save_accounts(accounts)
    return True, "OK"

def remove_account(port):
    accounts = [a for a in load_accounts() if a["port"] != port]
    save_accounts(accounts)
