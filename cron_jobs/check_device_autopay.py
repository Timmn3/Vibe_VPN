"""Обработка автопродлений подписок и отключение пользователей после лимита попыток."""

import asyncio
import json
from datetime import timedelta, datetime

from yookassa import Configuration
from yookassa import Payment

import database as db
from core.config_parser import YOOKASSA_SHOP_ID, YOOKASSA_TOKEN, corporate_tariffs
from core.create_bot import bot

Configuration.configure(YOOKASSA_SHOP_ID, YOOKASSA_TOKEN)


async def disable_user_vpn(user_id, tariff):
    """Отключить VPN-подписку пользователя после исчерпания попыток автоплатежа."""

    await db.set_user_vpn_status(user_id, tariff, 'disabled')


async def main():
    """
    Попытаться продлить подписки пользователей с автоплатежом.
    Создаёт платёж в YooKassa и ограничивает частоту повторных попыток.
    """
    user_vpns = await db.get_user_vpn_expired_sub_time_autopay()
    print(user_vpns)
    for user_vpn in user_vpns:
        user_id = user_vpn["user_id"]

        if user_vpn["autopay_attempts"] >= 3:
            await disable_user_vpn(user_id, user_vpn["tariff"])
        if user_vpn["last_autopay_try"] and user_vpn["last_autopay_try"] + timedelta(days=1) > datetime.now():
            print("continue")
            continue

        if user_vpn["tariff"] != "base":
            tariff_type = user_vpn["tariff"].split("_")[1]
            EXTEND_PRICE = corporate_tariffs["month"]["price"][tariff_type]
        elif user_vpn["to_extend_discount"] is not None and user_vpn["to_extend_discount"] > datetime.now():
            EXTEND_PRICE = 3
        else:
            EXTEND_PRICE = 3

        order = await db.add_order(user_id=user_id, order_type="extend", price=EXTEND_PRICE, days=30)
        order_id = order["order_id"]
        with open('/var/cache/cbr/daily_json.js') as data_file:
            data = json.load(data_file)
        # Пересчитываем стоимость в рубли по текущему курсу ЦБ РФ
        rub_amount = int(order["price"] * float(data['Valute']['USD']['Value']))
        data = {
            "amount": {
                "value": rub_amount,
                "currency": "RUB"
            },
            "capture": True,

            "payment_method_id": user_vpn["yookassa_payment_method"],
            "receipt": {
                "items": [{
                    "description": "Аренда сервера",
                    "amount": {"value": rub_amount, "currency": "RUB"},
                    "quantity": 1,
                    "vat_code": 1,
                    "payment_subject": "payment",
                    "payment_mode": "full_payment",
                }],
                "customer": {"email": "bills.group@mail.ru"}
            },
            "description": f"Аренда сервера",
            "metadata": {"order_id": order_id},
        }
        payment = Payment.create(data)
        await db.add_autopay_attempt(user_vpn["user_id"], user_vpn["tariff"])
        continue

    session = await bot.get_session()
    await session.close()


if __name__ == '__main__':
    asyncio.run(main())
