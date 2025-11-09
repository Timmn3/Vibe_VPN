"""Модуль partner содержит служебные функции приложения."""

from io import BytesIO
from urllib import parse

import qrcode as qrcode
import requests
from aiogram import Bot
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters import Text
from aiogram.types import CallbackQuery, Message, InputMediaPhoto

from states.user import WithdrawPhone, WithdrawCrypto
import database as db
import keyboards.user as user_kb
from core.config_parser import FileIDs, BOT_URL
from core.create_bot import dp
from utils import time_funcs, devices as device_utils, pay as pay_utils, vpn
from utils.payout import create_payout_cryptomus


async def partner_menu(bot: Bot, user_id, msg_id=None):
    """Описание функции partner_menu."""
    partner_url = f"https://t.me/{BOT_URL}?start={user_id}"
    img = qrcode.make(partner_url)
    stream = BytesIO()
    img.save(stream)
    stream.seek(0)
    ref_stat = await db.get_ref_stat(user_id)
    text_url = parse.quote(partner_url)
    share_url = f'https://t.me/share/url?url={text_url}'
    media = InputMediaPhoto(stream)
    text = f"""🤝Партнёрская программа

Приводи друзей и зарабатывай 15% с их пополнений, пожизненно!

⬇️Твоя реферальная ссылка:
└ {partner_url}

🏅Статистика:
├ Лично приглашённых: {ref_stat['users_count']}
├ Количество оплат: {ref_stat['orders_count']}
├ Всего заработано: {round(ref_stat['all_sum'] * 0.15, 2)}$
└ Доступно к выводу: {ref_stat['curr_sum']}$"""
    if msg_id is None:
        await bot.send_photo(user_id, stream, caption=text, reply_markup=user_kb.get_partner(share_url))
    else:
        print("REFRESH PARTNER STATS")
        print(await db.get_ref_stat(user_id))
        print("REFRESH PARTNER STATS")
        await bot.edit_message_media(media, user_id, msg_id)
        await bot.edit_message_caption(user_id, msg_id, caption=text, reply_markup=user_kb.get_partner(share_url))
@dp.message_handler(text="🤝Партнерская программа", state="*")
async def partner_menu_msg(message: Message, state: FSMContext):
    """Описание функции partner_menu_msg."""
    await state.finish()
    await partner_menu(message.bot, message.from_user.id)


@dp.callback_query_handler(text="back_to_partner")
async def back_to_partner(call: CallbackQuery, state: FSMContext):
    """Описание функции back_to_partner."""
    await partner_menu(call.bot, call.from_user.id, call.message.message_id)


@dp.callback_query_handler(text="withdraw", state="*")
async def withdraw(call: CallbackQuery, state: FSMContext):
    """Описание функции withdraw."""
    await state.finish()
    user = await db.get_user(call.from_user.id)
    if user["partner_balance"] < 3:
        return await call.answer("Минимальная сумма вывода - 3$", show_alert=True)
    media = InputMediaPhoto(FileIDs.logo)
    await call.message.edit_media(media)
    await call.message.edit_caption(
        "Вы можете вывести средства в криптовалюте или использовать для оплаты VPN⤵️",
        reply_markup=user_kb.withdraw
    )
    
    
#region Cryptomus
@dp.callback_query_handler(user_kb.withdraw_to_data.filter(deposit="crypto"))
async def withdraw_to_crypto(call: CallbackQuery, state: FSMContext):
    """Описание функции withdraw_to_crypto."""
    await call.message.edit_caption(
        "В какой криптовалюте вы хотите получить выплату?",
        reply_markup=user_kb.crypto_keyboard 
    )
    await state.set_state(WithdrawCrypto.currency)

# Обработчик выбора криптовалюты
@dp.callback_query_handler(Text(startswith="select_crypto:"), state=WithdrawCrypto.currency)
async def handle_crypto_currency(call: CallbackQuery, state: FSMContext):
    """
    Второй шаг: запросить сеть с помощью клавиатуры.
    """
    currency = call.data.split(":")[1].upper()
    await state.update_data(currency=currency)
    
    await call.message.edit_caption(
        f"Вы выбрали криптовалюту: {currency}. Теперь выберите сеть.",
        reply_markup=user_kb.network_keyboard 
    )
    await state.set_state(WithdrawCrypto.network)

# Обработчик выбора сети
@dp.callback_query_handler(Text(startswith="select_network:"), state=WithdrawCrypto.network)
async def handle_crypto_network(call: CallbackQuery, state: FSMContext):
    """Описание функции handle_crypto_network."""
    network = call.data.split(":")[1].upper()
    await state.update_data(network=network)
    
    await call.message.edit_caption(
        f"Вы выбрали сеть: {network}. Отправьте адрес вашего крипто-кошелька для вывода средств ⤵️",
        reply_markup=None  
    )
    await state.set_state(WithdrawCrypto.address)

# Обработчик для ввода адреса кошелька
@dp.message_handler(state=WithdrawCrypto.address)
async def handle_crypto_address(message: Message, state: FSMContext):
    """Описание функции handle_crypto_address."""
    crypto_address = message.text.strip()
    if len(crypto_address) < 20:
        await message.answer("Введите корректный адрес крипто-кошелька.")
        return

    await state.update_data(crypto_address=crypto_address)
    user = await db.get_user(message.from_user.id)
    data = await state.get_data()

    await message.answer(
        f"💸 Ваш запрос на вывод средств:\n"
        f"<b>Сумма</b>: {user['partner_balance']}$\n"
        f"<b>Валюта</b>: {data['currency']}\n"
        f"<b>Сеть</b>: {data['network']}\n"
        f"<b>Кошелёк</b>: {crypto_address}\n\n"
        f"Подтвердите запрос, чтобы продолжить.",
        reply_markup=user_kb.approve_withdraw_to_crypto
    )

# Обработчик подтверждения вывода
@dp.callback_query_handler(text="approve_withdraw_to_crypto", state=WithdrawCrypto.address)
async def approve_withdraw_to_crypto(call: CallbackQuery, state: FSMContext):
    """Описание функции approve_withdraw_to_crypto."""
    data = await state.get_data()
    user = await db.get_user(call.from_user.id)

    # Первоначальное сообщение о создании заявки
    initial_message = await call.message.edit_text(
        "🕒 Заявка на вывод средств успешно создана.\n"
        "Ожидайте подтверждения...\n\n"
        f"Сумма: {user['partner_balance']}$\n"
        f"Кошелёк: {data['crypto_address']}"
    )

    # Создаем заявку
    payout_response = create_payout_cryptomus(
        user_id=call.from_user.id,
        amount=user["partner_balance"],
        crypto_address=data["crypto_address"],
        currency=data["currency"],
        network=data["network"]
    )

    print(f"[DEBUG] Payout Response: {payout_response}")
    
    if payout_response.get("state") == 0:  # Положительный ответ
        payout_data = payout_response.get("result", {})
        commission = float(payout_data.get("commission", 0))  # Получаем комиссию из ответа
        amount = float(payout_data.get("amount", 0))  # Получаем сумму
        amount_after_commission = amount - commission  # Считаем сумму после комиссии

        await db.update_user_partner_balance(call.from_user.id, -user["partner_balance"])
        message_text = (
            f"✅ Заявка на вывод средств успешно завершена!\n"
            f"<b>Сумма</b>: {user['partner_balance']}$\n"
            f"<b>Кошелёк</b>: {data['crypto_address']}\n"
            f"<b>Комиссия составила</b>: {commission}$\n"
            f"<b>Сумма с учетом комиссии</b>: {amount_after_commission}$\n"
        )
    else:  # Ошибка при создании заявки
        error_message = payout_response.get("message", "Неизвестная ошибка при создании выплаты")
        message_text = f"❌ {error_message}"

    # Изменение описания сообщения
    if call.message.content_type == "photo" and call.message.caption:
        await call.message.edit_caption(message_text)
    else:
        await call.message.edit_text(message_text)

    # Завершаем состояние
    await state.finish()
#endregion

@dp.callback_query_handler(user_kb.withdraw_to_data.filter())
async def withdraw_to_data(call: CallbackQuery, state: FSMContext, callback_data: dict):
    """Описание функции withdraw_to_data."""
    deposit = callback_data["deposit"]
    user = await db.get_user(call.from_user.id)
    if deposit == "balance":
        await call.message.edit_caption(f"""
<b>Сумма</b>: {user['partner_balance']}$

Средства будут переведены на ваш баланс в боте""", reply_markup=user_kb.approve_withdraw_to_balance)
    elif deposit == "card":
        await call.message.edit_caption("Отправьте в сообщении номер вашего телефона в формате 79511231212",
                                        reply_markup=user_kb.withdraw_to_card_state)
        await state.set_state(WithdrawPhone.phone)


@dp.callback_query_handler(text="approve_withdraw_to_balance")
async def approve_withdraw_to_balance(call: CallbackQuery, state: FSMContext):
    """Описание функции approve_withdraw_to_balance."""
    user = await db.get_user(call.from_user.id)
    await db.update_user_balance(call.from_user.id, user["partner_balance"])
    await db.update_user_partner_balance(call.from_user.id, -user["partner_balance"])
    await call.message.edit_caption(f"💵Ваш баланс успешно пополнен\n<b>Сумма</b>: {user['partner_balance']}$")


@dp.message_handler(state=WithdrawPhone.phone)
async def withdraw_to_phone_state(message: Message, state: FSMContext):
    """Описание функции withdraw_to_phone_state."""
    if len(message.text) == 11 and message.text.isdigit() and message.text[0] == "7":
        await state.update_data(phone=message.text)
        await message.answer("Выберите банк", reply_markup=user_kb.banks)
        await state.set_state(WithdrawPhone.bank)
    else:
        return await message.answer("Введите правильный номер вашего телефона в формате 79511231212")


@dp.callback_query_handler(Text(startswith="bank:"), state=WithdrawPhone.bank)
async def approve_withdraw_to_balance(call: CallbackQuery, state: FSMContext):
    """Описание функции approve_withdraw_to_balance."""
    bank_id = call.data.split(":")[1]
    bank_name = call.data.split(":")[2]
    await state.update_data(bank_id=bank_id)
    await state.update_data(bank_name=bank_name)
    user = await db.get_user(call.from_user.id)
    data = await state.get_data()
    await call.message.edit_text(f"""
<b>Сумма</b>: {user['partner_balance']}$
<b>Реквизиты</b>: {data['phone']} {bank_name}""", reply_markup=user_kb.approve_withdraw_to_phone)


@dp.callback_query_handler(text="approve_withdraw_to_phone", state=WithdrawPhone.bank)
async def approve_withdraw_to_bank(call: CallbackQuery, state: FSMContext):
    """Описание функции approve_withdraw_to_bank."""
    return
    data = await state.get_data()
    user = await db.get_user(call.from_user.id)
    pay_utils.withdraw_to_phone(user["partner_balance"], data["phone"], data["bank_id"])
    await db.update_user_partner_balance(call.from_user.id, -user["partner_balance"])
    await call.message.edit_text(f"""
<b>Заявка на вывод успешно создана</b>

<b>Сумма к выводу</b>: {user['partner_balance']}$

<b>Реквизиты:</b> {data['phone']} {data['bank_name']}""")
