"""Модуль user содержит служебные функции приложения."""

import json

import aiogram.utils.exceptions
from aiogram.dispatcher import FSMContext
from aiogram.types import Message, CallbackQuery
from nats.js import JetStreamContext

import database as db
import keyboards.user as user_kb
from core.config_parser import FileIDs
from core.create_bot import dp
from handlers.account import account_menu
from utils import vpn

hello_msg = """🚀Green VPN не имеет ограничений по скорости и трафику

✅Смотрите YouTube без рекламы на всех устройствах

🔒Максимальная анонимность и безопасность

🔥Лучшая цена на рынке
"""

# @dp.message_handler(commands=['start', 'main'], state="*")
# async def start_command(message: Message, state: FSMContext, marzban):
#     # await nats.publish("mailing.1", json.dumps({"123": "123"}).encode())
#     await state.finish()
#     user = await db.get_user(message.from_user.id)
#     if user is None:
#         try:
#             inviter_id = int(message.get_args())
#         except ValueError:
#             inviter_id = None
#         if inviter_id == message.from_user.id:
#             inviter_id = None
#         user = await db.add_user(message.from_user.id, message.from_user.username, message.from_user.first_name,
#                                  inviter_id)
#         if inviter_id is not None:
#             await message.bot.send_message(inviter_id, f"""📈У Вас новый реферал
# └ Аккаунт: {message.from_user.id}""")
#         await message.answer(
#             "Для продолжения необходимо принять <a href='https://telegra.ph/Polzovatelskoe-soglashenie-v-GreenVPN-01-20'>Пользовательское соглашение</a>",
#             reply_markup=user_kb.approve_rules, disable_web_page_preview=True)
#         return
#     await message.answer_photo(FileIDs.logo, caption=hello_msg,
#                                reply_markup=user_kb.get_inline_menu())


@dp.callback_query_handler(text="show_menu")
async def func(call: CallbackQuery, state: FSMContext):
    """Описание функции func."""
    await account_menu(call.bot, call.from_user.id, msg_id=call.message.message_id)
    # await call.message.answer_photo(FileIDs.logo, caption=hello_msg,
    #                                 reply_markup=user_kb.get_inline_menu())
    # try:
    #     await call.message.delete()
    # except aiogram.utils.exceptions.MessageCantBeDeleted:
    #     pass


@dp.callback_query_handler(text="approve_rules", state="*")
async def back_to_menu(call: CallbackQuery, state: FSMContext):
    """Описание функции back_to_menu."""
    await account_menu(call.bot, call.from_user.id, msg_id=call.message.message_id)
    # await db.set_approve_rules(call.from_user.id, True)
    # await call.message.answer_photo(FileIDs.logo, caption=hello_msg,
    #                                 reply_markup=user_kb.get_inline_menu())
    # try:
    #     await call.message.delete()
    # except aiogram.utils.exceptions.MessageCantBeDeleted:
    #     pass


@dp.callback_query_handler(text="back_to_menu", state="*")
async def back_to_menu(call: CallbackQuery, state: FSMContext):
    """Описание функции back_to_menu."""
    await account_menu(call.bot, call.from_user.id, msg_id=call.message.message_id)
    # await call.message.edit_caption(caption=hello_msg,
    #                                 reply_markup=user_kb.get_inline_menu())


@dp.callback_query_handler(text="delete_msg")
async def delete_msg(call: CallbackQuery, state: FSMContext):
    """Описание функции delete_msg."""
    await call.message.delete()
