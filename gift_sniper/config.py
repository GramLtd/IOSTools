import os
from dotenv import load_dotenv

load_dotenv()


def _f(name, default):
    return float(os.getenv(name) or default)


BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ALLOWED_USERS = {int(x) for x in os.getenv("ALLOWED_USERS", "").replace(" ", "").split(",") if x}
PORTALS_AUTH = os.getenv("PORTALS_AUTH", "").strip()
TONNEL_AUTH = os.getenv("TONNEL_AUTH", "").strip()
MRKT_AUTH = os.getenv("MRKT_AUTH", "").strip()
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL") or 30)
FETCH_LIMIT = int(os.getenv("FETCH_LIMIT") or 100)
TONNEL_BUY_FEE = _f("TONNEL_BUY_FEE", 0.10)
PORTALS_SELL_FEE = _f("PORTALS_SELL_FEE", 0.05)
TONNEL_SELL_FEE = _f("TONNEL_SELL_FEE", 0.06)
MRKT_SELL_FEE = _f("MRKT_SELL_FEE", 0.05)
STATE_FILE = os.getenv("STATE_FILE", "state.json")
# Коллекции, которые парсятся всегда (через запятую), чтобы флор и редкие лоты были точными
WATCH_COLLECTIONS = [c.strip() for c in os.getenv("WATCH_COLLECTIONS", "").split(",") if c.strip()]
