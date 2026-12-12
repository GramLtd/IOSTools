from aiogram import Router

from . import admin, chat, menu, premium, profile, referral


def setup() -> Router:
    root = Router()
    # chat.router последним: в нём перехват всех сообщений для пересылки собеседнику
    for r in (admin.router, menu.router, premium.router, profile.router, referral.router, chat.router):
        root.include_router(r)
    return root
