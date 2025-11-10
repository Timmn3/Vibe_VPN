"""Модуль `bot_help` содержит хэндлеры Telegram-бота, связанные с разделом помощи пользователю.

Реализует:
- команду /help и кнопку «👨‍💻Помощь»;
- навигацию между разделами справки;
- показ инструкций по подключению VPN для разных устройств и протоколов.
"""

from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters import Text
from aiogram.types import Message, CallbackQuery

import database as db
import keyboards.user as user_kb
from core.config_parser import FileIDs
from core.create_bot import dp
from utils import vpn, time_funcs, devices as device_utils


text = """
<i>- Как оплатить подписку ❓
- Как пользоваться VPN-ом ❓
- Как изменить локацию ❓</i>

<b>Наша служба поддержки поможет вам в этих и любых других вопросах!</b>"""

text_2 = "<b>Наша служба поддержки поможет вам в любых вопросах!</b>"


@dp.message_handler(commands="help", state="*")
@dp.message_handler(text="👨‍💻Помощь", state="*")
async def help_menu(message: Message, state: FSMContext):
    """
    Отображает главное меню раздела помощи пользователю.

    Используется команда `/help` или кнопка «👨‍💻Помощь» в основном меню.
    Показывает логотип и сообщение с кнопкой для связи с поддержкой.
    """
    await state.finish()
    await message.answer_photo(FileIDs.logo, caption=text_2, reply_markup=user_kb.help_kb)


@dp.callback_query_handler(text="back_to_help")
async def back_to_help_menu(call: CallbackQuery, state: FSMContext):
    """
    Возвращает пользователя в главное меню помощи после просмотра инструкции.

    Используется кнопка «Назад».
    """
    await call.message.edit_caption(text_2, reply_markup=user_kb.help_kb)


@dp.callback_query_handler(Text(startswith="instructions"))
async def instructions(call: CallbackQuery, state: FSMContext):
    """
    Отображает меню выбора устройства для инструкции по подключению VPN.

    Если callback содержит двоеточие (`instructions:from_msg`),
    используется переданное значение для корректного возврата назад.
    """
    from_msg = "back_to_help"
    print(call.data)
    if ":" in call.data:
        from_msg = call.data.split(":")[1].split("_", 1)[1]
    await call.message.edit_caption("Выберите устройство для подключения:", reply_markup=user_kb.get_os(from_msg))


@dp.callback_query_handler(user_kb.help_instruction_protocol_data.filter())
async def help_instruction_protocol(call: CallbackQuery, state: FSMContext, callback_data: dict):
    """
    Отображает выбор операционной системы после выбора протокола.

    :param callback_data: словарь с ключом "protocol" — тип протокола (например, vless/vmess).
    """
    protocol = callback_data["protocol"]
    await call.message.edit_caption("<b>Какое у вас устройство?</b>", reply_markup=user_kb.get_help_instruction_os(protocol))


@dp.callback_query_handler(user_kb.help_instruction_os_data.filter())
async def help_instruction_os(call: CallbackQuery, state: FSMContext, callback_data: dict):
    """
    Показывает текстовую инструкцию по настройке VPN для выбранной ОС.

    :param callback_data: содержит:
        - protocol: тип VPN-протокола (например, vless);
        - os: операционная система (android, ios, macos, windows и т.д.).
    """
    protocol = callback_data["protocol"]
    os = callback_data["os"]
    await call.message.edit_caption(
        device_utils.instructions[protocol][os],
        reply_markup=user_kb.get_help_instruction(device_utils.app_urls[os]["url"], protocol)
    )
