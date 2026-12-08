import time
import bluestacks
from config import FARM_LOOP_DELAY

def farm_account(serial, log=print, stop_check=lambda: False):
    log(f"[{serial}] Логика фарма готова к работе")
    return 0
