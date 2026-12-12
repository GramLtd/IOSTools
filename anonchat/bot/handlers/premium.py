from datetime import timedelta

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, LabeledPrice, Message, PreCheckoutQuery

from .. import config, db, keyboards, texts

router = Router()


@router.message(Command("vip"))
@router.callback_query(F.data == "premium")
async def premium(event: Message | CallbackQuery, user: db.User):
    msg = event.message if isinstance(event, CallbackQuery) else event
    if isinstance(event, CallbackQuery):
        await event.answer()
    await msg.answer(texts.PREMIUM, reply_markup=keyboards.premium(not user.trial_used))


@router.message(Command("subscription"))
@router.callback_query(F.data == "sub")
async def subscription(event: Message | CallbackQuery, user: db.User):
    msg = event.message if isinstance(event, CallbackQuery) else event
    if isinstance(event, CallbackQuery):
        await event.answer()
    if user.premium:
        await msg.answer(f"💎 Premium активен до {user.premium_until:%d.%m.%Y %H:%M} UTC.\nАвтопродления нет.")
    else:
        await msg.answer("Premium не активен.", reply_markup=keyboards.premium(not user.trial_used))


@router.message(Command("unsub"))
async def unsub(message: Message):
    await message.answer("Автопродления нет: Premium просто закончится в срок, списаний не будет.")


@router.callback_query(F.data.startswith("buy:"))
async def buy(cb: CallbackQuery, user: db.User):
    plan = config.ALL_PLANS.get(cb.data.split(":")[1])
    if plan is None or (plan is config.TRIAL and user.trial_used):
        await cb.answer("Тариф недоступен", show_alert=True)
        return
    await cb.answer()
    await cb.bot.send_invoice(
        chat_id=user.id,
        title=f"Premium · {plan.title}",
        description=f"Premium на {plan.days} дн. Без автопродления.",
        payload=plan.code,
        currency="XTR",
        prices=[LabeledPrice(label=plan.title, amount=plan.stars)],
    )


@router.pre_checkout_query()
async def pre_checkout(q: PreCheckoutQuery, user: db.User):
    plan = config.ALL_PLANS.get(q.invoice_payload)
    if plan is None or q.total_amount != plan.stars:
        await q.answer(ok=False, error_message="Тариф изменился, откройте меню заново.")
    elif plan is config.TRIAL and user.trial_used:
        await q.answer(ok=False, error_message="Пробный период уже использован.")
    else:
        await q.answer(ok=True)


@router.message(F.successful_payment)
async def paid(message: Message, user: db.User):
    sp = message.successful_payment
    plan = config.ALL_PLANS[sp.invoice_payload]
    async with db.Session() as s:
        s.add(db.Payment(user_id=user.id, plan=plan.code, stars=sp.total_amount,
                         charge_id=sp.telegram_payment_charge_id))
        await s.commit()
    if plan is config.TRIAL:
        await db.set_fields(user.id, trial_used=True)
    until = await db.add_premium(user.id, timedelta(days=plan.days))
    await message.answer(f"✅ Оплата получена! 💎 Premium до {until:%d.%m.%Y %H:%M} UTC.")
