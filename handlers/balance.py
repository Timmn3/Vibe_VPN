"""Модуль `balance` содержит хэндлеры, связанные с оплатой и пополнением баланса/подписок.

В частности:
- подтверждение pre_checkout от Telegram,
- обработка успешной оплаты (в т.ч. через Telegram Stars) и фиксация её в БД.
"""

import json

import requests
from aiogram import Bot
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters import Text
from aiogram.types import CallbackQuery, Message, PreCheckoutQuery, LabeledPrice

import database as db
import keyboards.user as user_kb
from states.user import OtherTopUp
from core.create_bot import dp
from utils import time_funcs, devices as device_utils, pay as pay_utils, vpn


@dp.pre_checkout_query_handler()
async def approve_order(pre_checkout_query: PreCheckoutQuery):
    """
    Обязательный хэндлер Telegram для подтверждения счета (pre_checkout).

    Если сюда не ответить ok=True — пользователь не сможет завершить оплату.

    :param pre_checkout_query: Объект запроса на предварительную проверку платежа.
    """
    await pre_checkout_query.bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)


@dp.message_handler(content_types="successful_payment")
async def process_successful_payment(message: Message, marzban):
    """
    Обрабатывает успешную оплату от Telegram (successful_payment).

    Логика:
      1. Берём order_id из payload инвойса.
      2. Запускаем общий процесс зачисления/продления (`pay_utils.pay_process`).
      3. Сохраняем факт оплаты и сумму в БД через `set_order_fields`.

    :param message: Сообщение Telegram с полем `successful_payment`.
    :param marzban: Подключение/контекст для Marzban, чтобы сразу продлить VPN.
    """
    order_id = int(message.successful_payment.invoice_payload)
    await pay_utils.pay_process(message.bot, order_id, marzban, payment_system="stars")
    await db.set_order_fields(order_id, {"amount": message.successful_payment.total_amount})



@dp.callback_query_handler(Text(startswith="tg_stars:"))
async def back_to_buy_vpn(call: CallbackQuery, state: FSMContext):
    """
        Оплата через Telegram Stars.
        Берём курс USD из utils.pay.load_cbr_json() (он умеет и кэш, и сетевой запрос).
        На любой ошибке — безопасный дефолт 100 ₽ за $1.
        """
    order_id = int(call.data.split(":")[1])
    order = await db.get_order(order_id)

    # Курс доллара
    usd_rate = 100.0
    try:
        data = await pay_utils.load_cbr_json()  # async-версия загрузчика из utils/pay.py
        usd_rate = float(data["Valute"]["USD"]["Value"])
    except Exception as e:
        # Логировать можно через твой логгер, тут просто фолбэк
        usd_rate = 100.0

    rub_amount = int(order["price"] * usd_rate)

    await call.bot.send_invoice(
        chat_id=call.from_user.id,
        title="Оплата",
        description=f"💰 Сумма: {order['price']}$ | ♻️ Средства зачислятся автоматически",
        provider_token="",
        payload=str(order_id),
        currency="XTR",
        prices=[
            # stars считаются в 1/2 рубля, судя по твоей логике: оставляю как было
            LabeledPrice(label="Оплата", amount=int(rub_amount / 2))
        ],
        reply_markup=user_kb.get_tg_stars_pay()
    )
    await call.answer()
