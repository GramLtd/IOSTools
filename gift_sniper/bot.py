import asyncio
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

import config
from analyzer import find_deals, fmt, matches
from markets import portals, tonnel
from storage import Storage

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("bot")

store = Storage()
dp = Dispatcher()
last_stats = {"portals": 0, "tonnel": 0, "deals": 0}

HELP = """<b>Gift Sniper</b> — ищу NFT-подарки на Portals и Tonnel, выставленные заметно ниже рынка.

/settings — текущие настройки
/discount 15 — мин. скидка к следующему лоту, %
/profit 0.5 — мин. профит при перепродаже, TON
/maxprice 50 — макс. цена, TON (0 — без лимита)
/collections Plush Pepe, Durov's Cap — следить только за ними (пусто — все)
/markets portals tonnel — какие маркеты смотреть
/top — лучшие лоты прямо сейчас
/pause, /resume — выкл/вкл уведомления
/status — состояние парсеров"""


@dp.message.outer_middleware()
async def access(handler, event: Message, data):
    if config.ALLOWED_USERS and event.from_user.id not in config.ALLOWED_USERS:
        return await event.answer("⛔ Нет доступа")
    return await handler(event, data)


@dp.message(Command("start", "help"))
async def start(m: Message):
    store.user(m.from_user.id); store.save()
    await m.answer(HELP)


@dp.message(Command("settings"))
async def settings(m: Message):
    u = store.user(m.from_user.id)
    await m.answer(
        f"Уведомления: {'✅' if u['active'] else '⏸'}\n"
        f"Мин. скидка: {u['min_discount']}%\nМин. профит: {u['min_profit']} TON\n"
        f"Макс. цена: {u['max_price'] or '∞'} TON\n"
        f"Коллекции: {', '.join(u['collections']) or 'все'}\nМаркеты: {', '.join(u['markets'])}"
    )


def _num_cmd(field):
    async def h(m: Message, command: CommandObject):
        try:
            val = float((command.args or "").replace(",", "."))
            assert val >= 0
        except (ValueError, AssertionError):
            return await m.answer("Укажи число, например: /" + command.command + " 10")
        store.user(m.from_user.id)[field] = val; store.save()
        await m.answer("✅ Сохранено")
    return h


dp.message.register(_num_cmd("min_discount"), Command("discount"))
dp.message.register(_num_cmd("min_profit"), Command("profit"))
dp.message.register(_num_cmd("max_price"), Command("maxprice"))


@dp.message(Command("collections"))
async def collections(m: Message, command: CommandObject):
    cols = [c.strip() for c in (command.args or "").split(",") if c.strip()]
    store.user(m.from_user.id)["collections"] = cols; store.save()
    await m.answer("✅ Коллекции: " + (", ".join(cols) or "все"))


@dp.message(Command("markets"))
async def markets_cmd(m: Message, command: CommandObject):
    ms = [x for x in (command.args or "").lower().split() if x in ("portals", "tonnel")]
    if not ms:
        return await m.answer("Пример: /markets portals tonnel")
    store.user(m.from_user.id)["markets"] = ms; store.save()
    await m.answer("✅ Маркеты: " + ", ".join(ms))


@dp.message(Command("pause", "resume"))
async def pause(m: Message, command: CommandObject):
    store.user(m.from_user.id)["active"] = command.command == "resume"; store.save()
    await m.answer("▶️ Включено" if command.command == "resume" else "⏸ Пауза")


@dp.message(Command("status"))
async def status(m: Message):
    await m.answer(
        f"Portals: {'вкл' if config.PORTALS_AUTH else 'нет токена'}, лотов в последнем проходе: {last_stats['portals']}\n"
        f"Tonnel: {'вкл' if config.TONNEL_AUTH else 'нет токена'}, лотов: {last_stats['tonnel']}\n"
        f"Найдено сделок: {last_stats['deals']}\nИнтервал: {config.POLL_INTERVAL} c"
    )


@dp.message(Command("top"))
async def top(m: Message):
    u = store.user(m.from_user.id)
    deals = [d for d in last_deals if matches(d, {**u, "min_discount": 0, "min_profit": -1e9})][:5]
    if not deals:
        return await m.answer("Пока пусто — подожди первый проход парсера.")
    for d in deals:
        await m.answer(fmt(d), disable_web_page_preview=True)


last_deals = []


async def collect() -> list:
    cols = sorted({c for u in store.users.values() if u.get("active") for c in u.get("collections", [])})
    # если хоть кто-то следит за всеми коллекциями — берём общий поток
    if any(u.get("active") and not u.get("collections") for u in store.users.values()) or not cols:
        groups = [None]
    else:
        groups = [[c] for c in cols]
    listings, pc, tc = [], 0, 0
    for g in groups:
        tasks = []
        if config.PORTALS_AUTH:
            tasks.append(portals.fetch(config.PORTALS_AUTH, config.FETCH_LIMIT, g))
        if config.TONNEL_AUTH:
            tasks.append(tonnel.fetch(config.TONNEL_AUTH, config.FETCH_LIMIT, config.TONNEL_BUY_FEE, g))
        for res in await asyncio.gather(*tasks, return_exceptions=True):
            if isinstance(res, Exception):
                log.warning("fetch error: %r", res); continue
            listings += res
            pc += sum(l.market == "portals" for l in res)
            tc += sum(l.market == "tonnel" for l in res)
    last_stats.update(portals=pc, tonnel=tc)
    return listings


async def monitor(bot: Bot):
    global last_deals
    while True:
        try:
            listings = await collect()
            last_deals = find_deals(listings)
            last_stats["deals"] = len(last_deals)
            for d in last_deals:
                key = d.listing.key
                if store.seen.get(key) == d.listing.price:
                    continue
                store.seen[key] = d.listing.price
                for uid, u in store.users.items():
                    if u.get("active") and matches(d, store.user(int(uid))):
                        try:
                            await bot.send_message(int(uid), fmt(d), disable_web_page_preview=True)
                        except Exception as e:
                            log.warning("send %s: %r", uid, e)
            store.save()
        except Exception:
            log.exception("monitor loop")
        await asyncio.sleep(config.POLL_INTERVAL)


async def main():
    if not config.BOT_TOKEN:
        raise SystemExit("BOT_TOKEN не задан (.env)")
    bot = Bot(config.BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    asyncio.create_task(monitor(bot))
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
