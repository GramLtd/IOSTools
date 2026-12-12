from datetime import timedelta
from urllib.parse import quote

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from .. import config, db
from ..keyboards import B, kb

router = Router()


@router.message(Command("referals"))
@router.callback_query(F.data == "ref")
async def referals(event: Message | CallbackQuery, user: db.User):
    msg = event.message if isinstance(event, CallbackQuery) else event
    if isinstance(event, CallbackQuery):
        await event.answer()
    me = await msg.bot.me()
    link = f"https://t.me/{me.username}?start={user.id}"
    share = f"https://t.me/share/url?url={quote(link)}&text={quote('Анонимный чат — заходи!')}"
    rows = [[B(text="📨 Отправить приглашение", url=share)]]
    if user.ref_hours > 0:
        rows.append([B(text=f"🎁 Активировать {config.REF_HOURS} ч Premium", callback_data="ref:use")])
    rows.append([B(text="⭐ Получить за задания", callback_data="spons")])
    await msg.answer(
        f"• За каждого нового друга по вашей ссылке — активация 💎 Premium на {config.REF_HOURS} ч.\n"
        f"• За каждые {config.REF_BONUS_EVERY} друзей — Premium на {config.REF_BONUS_DAYS} дня 🔥\n\n"
        f"🌸 Приглашено: {user.referrals}\n🎁 Доступно активаций: {user.ref_hours}\n\n"
        f"Ваша ссылка:\n<code>{link}</code>",
        reply_markup=kb(*rows),
    )


@router.callback_query(F.data == "ref:use")
async def ref_use(cb: CallbackQuery, user: db.User):
    if user.ref_hours <= 0:
        await cb.answer("Нет доступных активаций", show_alert=True)
        return
    await db.inc(user.id, ref_hours=-1)
    until = await db.add_premium(user.id, timedelta(hours=config.REF_HOURS))
    await cb.answer(f"💎 Premium до {until:%d.%m %H:%M} UTC", show_alert=True)


@router.callback_query(F.data == "spons")
async def sponsors(cb: CallbackQuery, user: db.User):
    await cb.answer()
    items = await db.sponsors()
    if not items:
        await cb.message.answer("Сейчас заданий нет.")
        return
    if user.sponsor_claimed:
        await cb.message.answer("Вы уже получили награду за задания.")
        return
    rows = [[B(text=f"💎 {s.title}", url=s.url)] for s in items]
    rows.append([B(text="⭐ Проверить подписку", callback_data="spons:check")])
    await cb.message.answer(
        f"🎁 Подпишись на каналы ниже и получи 💎 Premium на {config.SPONSOR_REWARD_HOURS} ч (один раз).",
        reply_markup=kb(*rows),
    )


@router.callback_query(F.data == "spons:check")
async def sponsors_check(cb: CallbackQuery, user: db.User):
    if user.sponsor_claimed:
        await cb.answer("Награда уже получена", show_alert=True)
        return
    missing = []
    for s in await db.sponsors():
        try:
            m = await cb.bot.get_chat_member(s.chat_id, user.id)
            if m.status not in ("member", "administrator", "creator"):
                missing.append(s.title)
        except Exception:
            pass  # бот не админ в канале — канал не проверяем
    if missing:
        await cb.answer("Не подписаны: " + ", ".join(missing), show_alert=True)
        return
    await db.set_fields(user.id, sponsor_claimed=True)
    until = await db.add_premium(user.id, timedelta(hours=config.SPONSOR_REWARD_HOURS))
    await cb.answer(f"✅ Premium до {until:%d.%m %H:%M} UTC", show_alert=True)
