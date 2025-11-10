"""Модуль `user` содержит хэндлеры Telegram-бота, связанные с пользовательским интерфейсом и аккаунтом.

Включает:
- обработку команды `/start` (регистрацию и приветствие новых пользователей);
- переходы по кнопкам меню;
- подтверждение пользовательского соглашения;
- удаление сообщений и возврат к основному меню.
"""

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

hello_msg = """VibeVPN 🔥 не имеет ограничений по скорости и трафику

✅Смотрите YouTube без рекламы на всех устройствах

🔒Максимальная анонимность и безопасность

🔥Лучшая цена на рынке
"""

# @dp.message_handler(commands=['start', 'main'], state="*")
# async def start_command(message: Message, state: FSMContext, marzban):
#     """
#     Обрабатывает команду /start или /main.
#
#     Выполняет:
#       1. Проверку, есть ли пользователь в БД.
#       2. Если нет — создаёт новую запись с возможным `inviter_id` (рефералом).
#       3. Приглашает принять пользовательское соглашение.
#       4. Если пользователь уже есть — показывает главное меню.
#
#     :param message: Объект входящего сообщения Telegram.
#     :param state: FSM-состояние aiogram.
#     :param marzban: Контекст подключения к Marzban API.
#     """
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
    """
    Открывает главное меню пользователя при нажатии кнопки «show_menu».

    :param call: Объект CallbackQuery из Telegram.
    :param state: FSM-состояние aiogram.
    """
    await account_menu(call.bot, call.from_user.id, msg_id=call.message.message_id)
    # await call.message.answer_photo(FileIDs.logo, caption=hello_msg,
    #                                 reply_markup=user_kb.get_inline_menu())
    # try:
    #     await call.message.delete()
    # except aiogram.utils.exceptions.MessageCantBeDeleted:
    #     pass


@dp.callback_query_handler(text="approve_rules", state="*")
async def back_to_menu(call: CallbackQuery, state: FSMContext):
    """
    Обрабатывает нажатие на кнопку «Принять правила» (approve_rules).

    После подтверждения показывает главное меню аккаунта.

    :param call: Объект CallbackQuery из Telegram.
    :param state: FSM-состояние aiogram.
    """
    await account_menu(call.bot, call.from_user.id, msg_id=call.message.message_id)
    await db.set_approve_rules(call.from_user.id, True)
    await call.message.answer_photo(FileIDs.logo, caption=hello_msg,
                                    reply_markup=user_kb.get_inline_menu())
    try:
        await call.message.delete()
    except aiogram.utils.exceptions.MessageCantBeDeleted:
        pass


@dp.callback_query_handler(text="back_to_menu", state="*")
async def back_to_menu(call: CallbackQuery, state: FSMContext):
    """
    Возврат пользователя в главное меню при нажатии кнопки «Назад».

    :param call: Объект CallbackQuery из Telegram.
    :param state: FSM-состояние aiogram.
    """
    await account_menu(call.bot, call.from_user.id, msg_id=call.message.message_id)
    # await call.message.edit_caption(caption=hello_msg,
    #                                 reply_markup=user_kb.get_inline_menu())


@dp.callback_query_handler(text="delete_msg")
async def delete_msg(call: CallbackQuery, state: FSMContext):
    """
    Удаляет сообщение при нажатии кнопки «Удалить сообщение».

    :param call: Объект CallbackQuery из Telegram.
    :param state: FSM-состояние aiogram.
    """
    await call.message.delete()
