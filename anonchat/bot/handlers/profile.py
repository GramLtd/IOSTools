from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from .. import db, keyboards, texts
from ..keyboards import B, kb
from ..matching import matcher

router = Router()


class AgeForm(StatesGroup):
    age = State()


@router.message(Command("profile"))
@router.callback_query(F.data == "profile")
async def profile(event: Message | CallbackQuery, user: db.User):
    msg = event.message if isinstance(event, CallbackQuery) else event
    if isinstance(event, CallbackQuery):
        await event.answer()
    await msg.answer(texts.profile(user), reply_markup=keyboards.profile())


@router.callback_query(F.data == "setage")
async def ask_age(cb: CallbackQuery, state: FSMContext):
    await cb.answer()
    await state.set_state(AgeForm.age)
    await cb.message.answer("Напиши свой возраст числом (18–99).")


@router.message(AgeForm.age)
async def set_age(message: Message, user: db.User, state: FSMContext):
    text = (message.text or "").strip()
    if not text.isdigit() or not 18 <= int(text) <= 99:
        await message.answer("Бот только для совершеннолетних. Введи число от 18 до 99.")
        return
    await state.clear()
    await db.set_fields(user.id, age=int(text))
    from .menu import send_main
    await message.answer("✅ Возраст сохранён.")
    await send_main(message)


@router.callback_query(F.data == "setgender")
async def ask_gender(cb: CallbackQuery):
    await cb.answer()
    await cb.message.answer("Укажи свой пол:", reply_markup=keyboards.gender_set())


@router.callback_query(F.data == "resetrating")
async def reset_rating(cb: CallbackQuery, user: db.User):
    if not user.premium:
        await cb.answer("Доступно с 💎 Premium", show_alert=True)
        return
    await db.set_fields(user.id, fire=0, down=0, clown=0)
    await cb.answer("Оценки обнулены", show_alert=True)


@router.callback_query(F.data == "friends")
async def friends(cb: CallbackQuery, user: db.User):
    await cb.answer()
    ids = await db.friends_of(user.id)
    if not ids:
        await cb.message.answer("👥 Друзей пока нет. После диалога нажми «🤝 В друзья».")
        return
    rows = [[B(text=f"💬 Друг #{i}", callback_data=f"finv:{fid}"),
             B(text="❌", callback_data=f"fdel:{fid}")] for i, fid in enumerate(ids, 1)]
    await cb.message.answer("👥 Друзья (анонимно). Нажми, чтобы позвать в чат:", reply_markup=kb(*rows))


@router.callback_query(F.data.startswith("fdel:"))
async def friend_del(cb: CallbackQuery, user: db.User):
    await db.remove_friends(user.id, int(cb.data.split(":")[1]))
    await cb.answer("Удалён из друзей")


@router.callback_query(F.data.startswith("finv:"))
async def friend_invite(cb: CallbackQuery, user: db.User):
    fid = int(cb.data.split(":")[1])
    if fid not in await db.friends_of(user.id):
        await cb.answer("Это не ваш друг", show_alert=True)
        return
    if matcher.partner(user.id) or matcher.partner(fid):
        await cb.answer("Кто-то из вас сейчас в диалоге", show_alert=True)
        return
    await cb.answer("Приглашение отправлено")
    await cb.bot.send_message(fid, "🤝 Друг зовёт вас в чат.",
                              reply_markup=kb([B(text="✅ Принять", callback_data=f"facc:{user.id}")]))


@router.callback_query(F.data.startswith("facc:"))
async def friend_accept(cb: CallbackQuery, user: db.User):
    fid = int(cb.data.split(":")[1])
    if fid not in await db.friends_of(user.id):
        await cb.answer("Недоступно", show_alert=True)
        return
    if matcher.partner(user.id) or matcher.partner(fid):
        await cb.answer("Кто-то из вас уже в диалоге", show_alert=True)
        return
    matcher.pair(user.id, fid)
    await cb.answer()
    await cb.message.edit_reply_markup()
    for uid in (user.id, fid):
        await cb.bot.send_message(uid, "🤝 Чат с другом начат.\n/stop — закончить")
