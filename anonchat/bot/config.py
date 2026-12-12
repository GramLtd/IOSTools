import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _ids(raw: str) -> set[int]:
    return {int(x) for x in raw.replace(" ", "").split(",") if x}


BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
BOT_NAME = os.getenv("BOT_NAME", "Анонимный чат")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///bot.db")
ADMIN_IDS = _ids(os.getenv("ADMIN_IDS", ""))

TERMS_URL = os.getenv("TERMS_URL", "")
PRIVACY_URL = os.getenv("PRIVACY_URL", "")
SUPPORT_URL = os.getenv("SUPPORT_URL", "")
FAQ_URL = os.getenv("FAQ_URL", "")

ONLINE_WINDOW_MIN = 5          # "онлайн" = активность за последние N минут
REF_HOURS = 1                  # активация Premium за каждого друга
REF_BONUS_EVERY = 10           # каждые N друзей ...
REF_BONUS_DAYS = 3             # ... ещё столько дней Premium
SPONSOR_REWARD_HOURS = 3       # Premium за подписку на спонсоров (один раз)


@dataclass(frozen=True)
class Plan:
    code: str
    title: str
    days: int
    stars: int


# Оплата в Telegram Stars (XTR). Пробный тариф доступен один раз на аккаунт.
TRIAL = Plan("trial", "🔥 Пробный · 3 дня", 3, 1)
PLANS = [
    Plan("d1", "1 день", 1, 49),
    Plan("d7", "7 дней", 7, 199),
    Plan("d14", "14 дней", 14, 299),
    Plan("d30", "30 дней", 30, 449),
    Plan("y1", "1 год", 365, 1990),
]
ALL_PLANS = {p.code: p for p in [TRIAL, *PLANS]}
