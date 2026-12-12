from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message

from . import config, db


class UserMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        tg = data.get("event_from_user")
        if tg is None or tg.is_bot:
            return await handler(event, data)
        user, is_new = await db.touch_user(tg.id, tg.username)
        if user.banned and tg.id not in config.ADMIN_IDS:
            if isinstance(event, Message):
                await event.answer("⛔ Вы заблокированы за нарушение правил.")
            elif isinstance(event, CallbackQuery):
                await event.answer("⛔ Вы заблокированы", show_alert=True)
            return None
        data["user"] = user
        data["is_new"] = is_new
        return await handler(event, data)
