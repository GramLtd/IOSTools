import re

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramForbiddenError
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from .. import config, db, keyboards, texts
from ..keyboards import B, kb
from ..matching import Waiter, matcher

router = Router()

CONTACT_RE = re.compile(
    r"(@[a-z0-9_]{4,}|t\.me/|telegram\.(me|dog)/|https?://|www\.|\b[a-z0-9-]+\.(ru|com|net|org|me|io)\b"
    r"|\+?\d[\d\-\s()]{8,}\d)",
    re.IGNORECASE,
)


async def safe_send(bot: Bot, uid: int, text: str, **kw) -> bool:
    try:
        await bot.send_message(uid, text, **kw)
        return True
    except TelegramForbiddenError:
        return False


async def start_search(bot: Bot, user: db.User, want_gender: str | None, room: str) -> None:
    if matcher.partner(user.id):
        await bot.send_message(user.id, "Вы уже в диалоге. /next — следующий, /stop — закончить.")
        return
    if (want_gender or room == "adult") and not user.premium:
        await bot.send_message(user.id, "Эта функция доступна с 💎 Premium.",
                               reply_markup=keyboards.premium(not user.trial_used))
        return
    if room == "adult" and not user.adult_ok:
        await bot.send_message(user.id, texts.ADULT_CONFIRM,
                               reply_markup=kb([B(text="✅ Мне 18+, согласен(на)", callback_data="adult:ok")]))
        return
    pid = matcher.find(Waiter(user.id, user.gender, want_gender, room, user.premium))
    if pid is None:
        await bot.send_message(user.id, "🔎 Ищем собеседника…\n/stop — отменить поиск")
        return
    for a, b in ((user.id, pid), (pid, user.id)):
        await db.inc(a, dialogs=1)
        other = await db.get_user(b)
        info = f"\n{texts.gender_name(other.gender)}, {other.age or '?'} · {other.fire}🔥 {other.down}👎 {other.clown}🤡"
        if not await safe_send(bot, a, "🎉 Собеседник найден!" + info + "\n\n/next — следующий\n/stop — закончить"):
            await end_dialog(bot, a)


async def end_dialog(bot: Bot, uid: int) -> int | None:
    pid = matcher.end(uid)
    if pid is None:
        return None
    await safe_send(bot, uid, "Диалог завершён. Оцени собеседника:", reply_markup=keyboards.rate(pid))
    await safe_send(bot, pid, "😔 Собеседник закончил диалог. Оцени его:\n/search — найти нового",
                    reply_markup=keyboards.rate(uid))
    return pid


@router.message(Command("search"))
async def cmd_search(message: Message, user: db.User):
    await start_search(message.bot, user, None, "any")


@router.callback_query(F.data.startswith("search:"))
async def cb_search(cb: CallbackQuery, user: db.User):
    await cb.answer()
    kind = cb.data.split(":")[1]
    if kind == "any":
        await start_search(cb.bot, user, None, "any")
    elif not user.premium:
        await cb.message.answer("Эта функция доступна с 💎 Premium.",
                                reply_markup=keyboards.premium(not user.trial_used))
    else:
        room = "adult" if kind == "adult" else "any"
        await cb.message.answer("Кого ищем?", reply_markup=keyboards.gender_search(room))


@router.callback_query(F.data.startswith("find:"))
async def cb_find(cb: CallbackQuery, user: db.User):
    await cb.answer()
    _, room, g = cb.data.split(":")
    await start_search(cb.bot, user, None if g == "-" else g, room)


@router.callback_query(F.data == "adult:ok")
async def adult_ok(cb: CallbackQuery, user: db.User):
    await db.set_fields(user.id, adult_ok=True)
    await cb.answer("Подтверждено")
    await cb.message.edit_reply_markup()
    await cb.message.answer("Кого ищем в чате 18+?", reply_markup=keyboards.gender_search("adult"))


@router.message(Command("stop"))
async def cmd_stop(message: Message):
    if await end_dialog(message.bot, message.from_user.id) is None:
        if matcher.leave_queue(message.from_user.id):
            await message.answer("Поиск отменён.")
        else:
            await message.answer("Вы не в диалоге. /search — найти собеседника.")


@router.message(Command("next"))
async def cmd_next(message: Message, user: db.User):
    await end_dialog(message.bot, user.id)
    want, room = matcher.last_search.get(user.id, (None, "any"))
    await start_search(message.bot, user, want, room)


@router.message(Command("sharelink"))
async def sharelink(message: Message, user: db.User):
    pid = matcher.partner(user.id)
    if not pid:
        await message.answer("Вы не в диалоге.")
        return
    if not user.premium:
        await message.answer("/sharelink доступен с 💎 Premium.", reply_markup=keyboards.premium(not user.trial_used))
        return
    if not message.from_user.username:
        await message.answer("Сначала задайте username в настройках Telegram.")
        return
    await safe_send(message.bot, pid, "🔗 Собеседник поделился своим аккаунтом:",
                    reply_markup=kb([B(text="Открыть профиль", url=f"https://t.me/{message.from_user.username}")]))
    await message.answer("✅ Ссылка отправлена собеседнику.")


@router.callback_query(F.data.startswith("rate:"))
async def rate(cb: CallbackQuery, user: db.User):
    _, target, kind = cb.data.split(":")
    target = int(target)
    if matcher.last_partner.get(user.id) != target:
        await cb.answer("Оценка недоступна", show_alert=True)
        return
    matcher.last_partner.pop(user.id, None)  # одна реакция на диалог
    await cb.message.edit_reply_markup()
    if kind in ("fire", "down", "clown"):
        await db.inc(target, **{kind: 1})
        await cb.answer("Спасибо за оценку!")
    elif kind == "friend":
        await cb.answer("Запрос отправлен")
        await safe_send(cb.bot, target, "🤝 Прошлый собеседник хочет добавить вас в друзья.",
                        reply_markup=kb([B(text="✅ Принять", callback_data=f"fok:{user.id}")]))
        matcher.last_partner[target] = user.id  # разрешаем принять
    elif kind == "report":
        await cb.answer("Жалоба отправлена модераторам", show_alert=True)
        for admin in config.ADMIN_IDS:
            await safe_send(cb.bot, admin, f"⚠️ Жалоба на <code>{target}</code> от <code>{user.id}</code>\n"
                                           f"/ban {target}")


@router.callback_query(F.data.startswith("fok:"))
async def friend_ok(cb: CallbackQuery, user: db.User):
    other = int(cb.data.split(":")[1])
    await cb.message.edit_reply_markup()
    await db.add_friends(user.id, other)
    await cb.answer("Добавлено в друзья")
    await safe_send(cb.bot, other, "🤝 Запрос в друзья принят! Список — в профиле.")


@router.message()
async def relay(message: Message, user: db.User):
    pid = matcher.partner(user.id)
    if not pid:
        await message.answer("Вы не в диалоге. /search — найти собеседника.")
        return
    text = message.text or message.caption or ""
    if CONTACT_RE.search(text) or message.contact or message.forward_origin:
        await message.answer("🚫 Ссылки, username, контакты и пересылки отправлять нельзя. "
                             "Используйте /sharelink (Premium).")
        return
    try:
        await message.bot.copy_message(pid, message.chat.id, message.message_id, protect_content=True)
    except TelegramForbiddenError:
        await end_dialog(message.bot, user.id)
