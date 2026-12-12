import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.types import BotCommand

from . import config, db
from .handlers import setup
from .middlewares import UserMiddleware

COMMANDS = [
    ("start", "🚀 перезапуск бота"), ("search", "🔎 начать поиск"), ("next", "➡️ следующий собеседник"),
    ("stop", "⛔ остановить диалог"), ("sharelink", "📤 поделиться аккаунтом (Premium)"),
    ("profile", "👤 профиль"), ("referals", "👥 пригласить друзей"), ("vip", "💎 о Premium"),
    ("subscription", "💳 моя подписка"), ("rules", "📜 правила"), ("help", "❓ справка"),
]


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    if not config.BOT_TOKEN:
        raise SystemExit("Задайте BOT_TOKEN в .env")
    await db.init_db()
    bot = Bot(config.BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher()
    mw = UserMiddleware()
    for obs in (dp.message, dp.callback_query, dp.pre_checkout_query):
        obs.outer_middleware(mw)
    dp.include_router(setup())
    await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in COMMANDS])
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
