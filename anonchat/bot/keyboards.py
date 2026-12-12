from aiogram.types import InlineKeyboardButton as B
from aiogram.types import InlineKeyboardMarkup

from . import config


def kb(*rows: list[B]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[r for r in rows if r])


def main_menu() -> InlineKeyboardMarkup:
    return kb(
        [B(text="💬 Поиск собеседника", callback_data="search:any")],
        [B(text="⚧ Поиск по полу", callback_data="search:gender"),
         B(text="🔞 Чат 18+", callback_data="search:adult")],
        [B(text="⭐ Premium", callback_data="premium"), B(text="ℹ️ О боте", callback_data="about")],
        [B(text="👤 Профиль", callback_data="profile")],
    )


def gender_set() -> InlineKeyboardMarkup:
    return kb([B(text="♂️ Парень", callback_data="gender:m"), B(text="♀️ Девушка", callback_data="gender:f")])


def gender_search(room: str) -> InlineKeyboardMarkup:
    return kb(
        [B(text="♂️ Парни", callback_data=f"find:{room}:m"), B(text="♀️ Девушки", callback_data=f"find:{room}:f")],
        [B(text="🎲 Любой", callback_data=f"find:{room}:-")],
    )


def rate(target: int) -> InlineKeyboardMarkup:
    return kb(
        [B(text="🔥", callback_data=f"rate:{target}:fire"),
         B(text="👎", callback_data=f"rate:{target}:down"),
         B(text="🤡", callback_data=f"rate:{target}:clown")],
        [B(text="🤝 В друзья", callback_data=f"rate:{target}:friend"),
         B(text="⚠️ Пожаловаться", callback_data=f"rate:{target}:report")],
    )


def premium(trial_available: bool) -> InlineKeyboardMarkup:
    rows = []
    if trial_available:
        t = config.TRIAL
        rows.append([B(text=f"{t.title} · {t.stars} ⭐", callback_data=f"buy:{t.code}")])
    for p in config.PLANS:
        rows.append([B(text=f"💎 {p.title} · {p.stars} ⭐", callback_data=f"buy:{p.code}")])
    rows.append([B(text="Моя подписка", callback_data="sub")])
    return kb(*rows)


def about() -> InlineKeyboardMarkup:
    links = [("📖 Пользовательское соглашение", config.TERMS_URL),
             ("🔒 Политика конфиденциальности", config.PRIVACY_URL),
             ("🎓 Поддержка", config.SUPPORT_URL), ("❓ FAQ", config.FAQ_URL)]
    return kb(*[[B(text=t, url=u)] for t, u in links if u], [B(text="◀️ Назад", callback_data="menu")])


def profile() -> InlineKeyboardMarkup:
    return kb(
        [B(text="📅 Возраст", callback_data="setage"), B(text="⚧ Пол", callback_data="setgender")],
        [B(text="👥 Друзья", callback_data="friends")],
        [B(text="💎 Обнулить оценки", callback_data="resetrating")],
        [B(text="👫 Пригласить друга", callback_data="ref")],
    )
