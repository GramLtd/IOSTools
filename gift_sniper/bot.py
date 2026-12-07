import asyncio
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

import config
from analyzer import find_deals, fmt, reasons
from markets import mrkt, portals, tonnel
from storage import Storage

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("bot")

store = Storage()
dp = Dispatcher()
MARKETS = ("portals", "mrkt", "tonnel")
last_stats = {"portals": 0, "mrkt": 0, "tonnel": 0, "deals": 0}

HELP = """<b>Gift Sniper</b> — ищу NFT-подарки на Portals, MRKT и Tonnel, выставленные заметно ниже рынка.

/settings — текущие настройки
/discount 15 — мин. скидка к следующему лоту, %
/profit 0.5 — мин. профит при перепродаже, TON
/maxprice 50 — макс. цена, TON (0 — без лимита)
/collections Plush Pepe, Durov's Cap — следить только за ними (пусто — все)
/markets portals mrkt — какие маркеты смотреть (portals, mrkt, tonnel)

<b>Редкие атрибуты по флору</b>
/tol 10 — «по флору» = не дороже флора коллекции на X%
/black on|off — чёрный фон по флору
/mono on|off — монохром (цвет фона = цвет модели) по флору
/rare 1 — модель с редкостью ≤ X% по флору (0 — выкл)
/combo add Plush Pepe | Amalgam | Onyx Black | * — своё сочетание (коллекция | модель | фон | узор, * — любое)
/combo list, /combo del 1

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
        f"Коллекции: {', '.join(u['collections']) or 'все'}\nМаркеты: {', '.join(u['markets'])}\n\n"
        f"По флору (+{u['floor_tol']}%): чёрный фон {'✅' if u['black'] else '❌'}, "
        f"монохром {'✅' if u['mono'] else '❌'}, редкая модель ≤{u['rare_model'] or '—'}%\n"
        f"Комбо: {len(u['combos'])}"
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
dp.message.register(_num_cmd("floor_tol"), Command("tol"))
dp.message.register(_num_cmd("rare_model"), Command("rare"))


@dp.message(Command("black", "mono"))
async def toggle(m: Message, command: CommandObject):
    arg = (command.args or "").strip().lower()
    if arg not in ("on", "off"):
        return await m.answer(f"Пример: /{command.command} on")
    store.user(m.from_user.id)[command.command] = arg == "on"; store.save()
    await m.answer("✅ Сохранено")


def _combo_str(c):
    return " | ".join(c.get(k) or "*" for k in ("collection", "model", "backdrop", "symbol"))


@dp.message(Command("combo"))
async def combo(m: Message, command: CommandObject):
    u = store.user(m.from_user.id)
    action, _, rest = (command.args or "list").strip().partition(" ")
    if action == "add":
        parts = [p.strip() for p in rest.split("|")] + ["*"] * 4
        if all(p in ("", "*") for p in parts[:4]):
            return await m.answer("Пример: /combo add Plush Pepe | * | Onyx Black | *")
        u["combos"].append(dict(zip(("collection", "model", "backdrop", "symbol"), parts[:4])))
    elif action == "del":
        try:
            u["combos"].pop(int(rest) - 1)
        except (ValueError, IndexError):
            return await m.answer("Неверный номер")
    store.save()
    await m.answer("\n".join(f"{i}. {_combo_str(c)}" for i, c in enumerate(u["combos"], 1)) or "Комбо нет")


@dp.message(Command("collections"))
async def collections(m: Message, command: CommandObject):
    cols = [c.strip() for c in (command.args or "").split(",") if c.strip()]
    store.user(m.from_user.id)["collections"] = cols; store.save()
    await m.answer("✅ Коллекции: " + (", ".join(cols) or "все"))


@dp.message(Command("markets"))
async def markets_cmd(m: Message, command: CommandObject):
    ms = [x for x in (command.args or "").lower().split() if x in MARKETS]
    if not ms:
        return await m.answer("Пример: /markets portals mrkt")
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
        f"MRKT: {'вкл' if config.MRKT_AUTH else 'нет токена'}, лотов: {last_stats['mrkt']}\n"
        f"Tonnel: {'вкл' if config.TONNEL_AUTH else 'нет токена'}, лотов: {last_stats['tonnel']}\n"
        f"Подходящих лотов (по всем юзерам): {last_stats['deals']}\nИнтервал: {config.POLL_INTERVAL} c"
    )


@dp.message(Command("top"))
async def top(m: Message):
    u = store.user(m.from_user.id)
    found = [(d, r) for d in last_deals if (r := reasons(d, u))]
    found.sort(key=lambda x: (-len(x[1]), -x[0].discount))
    if not found:
        return await m.answer("Сейчас подходящих лотов нет (или парсер ещё не прошёл).")
    for d, r in found[:5]:
        await m.answer(fmt(d, r), disable_web_page_preview=True)


last_deals = []


async def collect() -> list:
    active = [u for u in store.users.values() if u.get("active")]
    cols = set(config.WATCH_COLLECTIONS)
    for u in active:
        cols.update(u.get("collections", []))
        cols.update(c["collection"] for c in u.get("combos", []) if c.get("collection") not in (None, "", "*"))
    groups = [[c] for c in sorted(cols)]
    # если кто-то следит за всеми коллекциями — плюс общий поток самых дешёвых
    if any(not u.get("collections") for u in active) or not groups:
        groups.insert(0, None)
    listings, counts = [], dict.fromkeys(MARKETS, 0)
    for g in groups:
        tasks = []
        if config.PORTALS_AUTH:
            tasks.append(portals.fetch(config.PORTALS_AUTH, config.FETCH_LIMIT, g))
        if config.MRKT_AUTH:
            tasks.append(mrkt.fetch(config.MRKT_AUTH, config.FETCH_LIMIT, g))
        if config.TONNEL_AUTH:
            tasks.append(tonnel.fetch(config.TONNEL_AUTH, config.FETCH_LIMIT, config.TONNEL_BUY_FEE, g))
        for res in await asyncio.gather(*tasks, return_exceptions=True):
            if isinstance(res, Exception):
                log.warning("fetch error: %r", res); continue
            listings += res
            for l in res:
                counts[l.market] += 1
    last_stats.update(counts)
    return listings


async def monitor(bot: Bot):
    global last_deals
    while True:
        try:
            listings = await collect()
            last_deals = find_deals(listings)
            last_stats["deals"] = 0
            for d in last_deals:
                for uid in list(store.users):
                    u = store.user(int(uid))
                    if not u["active"] or not (why := reasons(d, u)):
                        continue
                    last_stats["deals"] += 1
                    seen_key = f"{uid}:{d.listing.key}"
                    if store.seen.get(seen_key) == d.listing.price:
                        continue
                    store.seen[seen_key] = d.listing.price
                    try:
                        await bot.send_message(int(uid), fmt(d, why), disable_web_page_preview=True)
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
