import asyncio
from datetime import timedelta

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message
from sqlalchemy import func, select

from .. import config, db
from ..matching import matcher
from .chat import end_dialog

router = Router()
router.message.filter(F.from_user.id.in_(config.ADMIN_IDS))

HELP = (
    "/stats — статистика\n/broadcast — ответьте этой командой на сообщение для рассылки\n"
    "/ban ID, /unban ID\n/premium ID ДНЕЙ — выдать Premium\n"
    "/addsponsor CHAT_ID URL Название\n/sponsors, /delsponsor N\n/refund ID CHARGE_ID"
)


@router.message(Command("admin"))
async def admin_help(message: Message):
    await message.answer(HELP)


@router.message(Command("stats"))
async def stats(message: Message):
    async with db.Session() as s:
        total = await s.scalar(select(func.count()).select_from(db.User))
        prem = await s.scalar(select(func.count()).where(db.User.premium_until > db.now()))
        stars = await s.scalar(select(func.coalesce(func.sum(db.Payment.stars), 0)).where(~db.Payment.refunded))
    online = await db.online_counts()
    await message.answer(
        f"👥 Всего: {total}\n💎 Premium: {prem}\n🟢 Онлайн: {online['m']}♂️ {online['f']}♀️\n"
        f"🔎 В очереди: {len(matcher.queue)}\n💬 Диалогов: {len(matcher.partners) // 2}\n⭐ Выручка: {stars}"
    )


@router.message(Command("broadcast"))
async def broadcast(message: Message):
    src = message.reply_to_message
    if not src:
        await message.answer("Ответьте командой на сообщение, которое нужно разослать.")
        return
    async with db.Session() as s:
        ids = (await s.scalars(select(db.User.id).where(~db.User.banned))).all()
    ok = 0
    for uid in ids:
        try:
            await message.bot.copy_message(uid, src.chat.id, src.message_id)
            ok += 1
        except Exception:
            pass
        await asyncio.sleep(0.05)
    await message.answer(f"Разослано: {ok}/{len(ids)}")


@router.message(Command("ban", "unban"))
async def ban(message: Message, command: CommandObject):
    if not (command.args or "").isdigit():
        await message.answer("Укажите ID")
        return
    uid, banned = int(command.args), command.command == "ban"
    await db.set_fields(uid, banned=banned)
    if banned:
        await end_dialog(message.bot, uid)
        matcher.leave_queue(uid)
    await message.answer("Готово")


@router.message(Command("premium"))
async def give_premium(message: Message, command: CommandObject):
    try:
        uid, days = map(int, (command.args or "").split())
    except ValueError:
        await message.answer("/premium ID ДНЕЙ")
        return
    until = await db.add_premium(uid, timedelta(days=days))
    await message.answer(f"Premium до {until:%d.%m.%Y %H:%M}")


@router.message(Command("addsponsor"))
async def add_sponsor(message: Message, command: CommandObject):
    parts = (command.args or "").split(maxsplit=2)
    if len(parts) != 3:
        await message.answer("/addsponsor CHAT_ID URL Название (бот должен быть админом канала)")
        return
    async with db.Session() as s:
        s.add(db.Sponsor(chat_id=int(parts[0]), url=parts[1], title=parts[2]))
        await s.commit()
    await message.answer("Спонсор добавлен")


@router.message(Command("sponsors"))
async def list_sponsors(message: Message):
    items = await db.sponsors()
    await message.answer("\n".join(f"{s.id}. {s.title} {s.chat_id} {s.url}" for s in items) or "Пусто")


@router.message(Command("delsponsor"))
async def del_sponsor(message: Message, command: CommandObject):
    async with db.Session() as s:
        if (row := await s.get(db.Sponsor, int(command.args or 0))):
            await s.delete(row)
            await s.commit()
    await message.answer("Готово")


@router.message(Command("refund"))
async def refund(message: Message, command: CommandObject):
    try:
        uid, charge = (command.args or "").split()
        uid = int(uid)
    except ValueError:
        await message.answer("/refund ID CHARGE_ID")
        return
    async with db.Session() as s:
        pay = await s.scalar(select(db.Payment).where(db.Payment.charge_id == charge, db.Payment.user_id == uid))
        if not pay or pay.refunded:
            await message.answer("Платёж не найден или уже возвращён")
            return
        await message.bot.refund_star_payment(user_id=uid, telegram_payment_charge_id=charge)
        pay.refunded = True
        await s.commit()
    plan = config.ALL_PLANS.get(pay.plan)
    if plan:
        await db.add_premium(uid, -timedelta(days=plan.days))
    await message.answer("✅ Возврат выполнен")
