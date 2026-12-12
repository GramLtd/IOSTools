from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .. import config, db, keyboards, texts
from .profile import AgeForm

router = Router()


async def send_main(message: Message) -> None:
    await message.answer(texts.main(await db.online_counts()), reply_markup=keyboards.main_menu())


async def onboarding(message: Message, user: db.User, state: FSMContext) -> bool:
    """Просит заполнить пол/возраст. True — если анкета ещё не заполнена."""
    if user.gender is None:
        await message.answer("Укажи свой пол:", reply_markup=keyboards.gender_set())
        return True
    if user.age is None:
        await state.set_state(AgeForm.age)
        await message.answer("Сколько тебе лет? Напиши число (18–99).")
        return True
    return False


@router.message(CommandStart())
async def start(message: Message, command: CommandObject, user: db.User, is_new: bool, state: FSMContext):
    if is_new and command.args and command.args.isdigit():
        ref_id = int(command.args)
        if ref_id != user.id and await db.get_user(ref_id):
            await db.set_fields(user.id, referrer_id=ref_id)
            await db.inc(ref_id, referrals=1, ref_hours=config.REF_HOURS)
            ref = await db.get_user(ref_id)
            note = f"🎉 По вашей ссылке пришёл новый друг! +{config.REF_HOURS} ч Premium доступно в /referals."
            if ref.referrals % config.REF_BONUS_EVERY == 0:
                from datetime import timedelta
                await db.add_premium(ref_id, timedelta(days=config.REF_BONUS_DAYS))
                note += f"\n🔥 {ref.referrals} приглашённых — Premium на {config.REF_BONUS_DAYS} дня начислен!"
            try:
                await message.bot.send_message(ref_id, note)
            except Exception:
                pass
    if not await onboarding(message, user, state):
        await send_main(message)


@router.callback_query(F.data == "menu")
async def menu_cb(cb: CallbackQuery):
    await cb.answer()
    await send_main(cb.message)


@router.message(Command("help"))
@router.callback_query(F.data == "about")
async def about(event: Message | CallbackQuery):
    msg = event.message if isinstance(event, CallbackQuery) else event
    if isinstance(event, CallbackQuery):
        await event.answer()
    await msg.answer(texts.HELP, reply_markup=keyboards.about())


@router.message(Command("rules"))
async def rules(message: Message):
    await message.answer(texts.RULES)


@router.callback_query(F.data.startswith("gender:"))
async def gender_chosen(cb: CallbackQuery, user: db.User, state: FSMContext):
    g = cb.data.split(":")[1]
    await db.set_fields(user.id, gender=g)
    user.gender = g
    await cb.answer("Сохранено")
    await cb.message.edit_text(f"Пол: {texts.gender_name(g)}")
    if not await onboarding(cb.message, user, state):
        await send_main(cb.message)
