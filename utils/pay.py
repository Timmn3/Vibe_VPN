"""Модуль pay содержит служебные функции приложения."""

import base64
import binascii
import hashlib
import hmac
import json
from datetime import timedelta, datetime
import os
from typing import Any, Dict

import aiogram.utils.exceptions
import aiohttp
import requests
from aiogram import Bot
from nacl.bindings import crypto_sign, crypto_sign_BYTES
from yoomoney import Quickpay, Client

import database as db
from core.config_parser import CODER, marzban_user_prefix
from core.config_parser import (
    fkwallet_api_key,
    shop_id_lava,
    api_key_lava,
    freekassa_shop_id,
    freekassa_secret1,
    cryptomus_shop_id as MERCHANT_UUID,
    cryptomus_secret1 as API_KEY,
    callback_url,
    fkwallet_wallet_id,
    streampay_api_key,
)
from core.logging_config import log_bot_event, log_error, log_user_action
from database import add_device, get_devices_by_user_id, get_free_server
from keyboards import user as user_kb
from utils import pay as pay_utils
from utils.user_vpn import create_user_vpn
from yookassa import Payment

CBR_CACHE_PATH = "/var/cache/cbr/daily_json.js"
CBR_URL = "https://www.cbr-xml-daily.ru/daily_json.js"


# pay.py

async def load_cbr_json() -> Dict[str, Any]:
    """
    Возвращает JSON с курсами ЦБ.
    1) Если есть локальный кэш (Linux-сервера часто кладут файл сюда) — читаем его.
    2) Если файла нет — качаем онлайн и (по возможности) кэшируем.
    Важно: endpoint ЦБ может отдавать Content-Type: application/javascript,
    поэтому просим aiohttp не проверять тип контента (content_type=None).
    """
    # 1) Пытаемся прочесть локальный кэш (если он реально существует)
    if os.path.exists(CBR_CACHE_PATH):
        try:
            with open(CBR_CACHE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            # повреждённый файл — игнорируем и пойдём в сеть
            pass

    # 2) Качаем актуальные курсы
    async with aiohttp.ClientSession() as session:
        async with session.get(CBR_URL, timeout=7) as resp:
            resp.raise_for_status()
            # У ЦБ бывает application/javascript -> отключаем проверку типа
            data = await resp.json(content_type=None)

    # 3) Пишем кэш (если получится)
    try:
        os.makedirs(os.path.dirname(CBR_CACHE_PATH), exist_ok=True)
        with open(CBR_CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception:
        pass

    return data



async def get_currency_rate(code: str = "USD") -> float:
    """
    Удобный хелпер: вернуть курс валюты к рублю по коду (USD, EUR, ...).
    Если валюты нет — бросаем ValueError.
    """
    data = await load_cbr_json()
    valute = data.get("Valute", {})
    item = valute.get(code.upper())
    if not item or "Value" not in item:
        raise ValueError(f"Валюта {code!r} не найдена в ответе ЦБ.")
    return float(item["Value"])


def usd_to_rub(amount):
    """
    Быстрый пересчёт USD->RUB.
    1) Пытаемся прочитать локальный кэш, если он есть.
    2) Если кэша нет — пробуем онлайн-запрос (requests).
    3) В случае любой ошибки используем безопасный дефолт 100.
    """
    rate = 100.0  # дефолт на чёрный день
    # 1) Пробуем локальный кэш
    try:
        if os.path.exists(CBR_CACHE_PATH):
            with open(CBR_CACHE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            rate = float(data['Valute']['USD']['Value'])
            return int(round(amount * rate))
    except Exception:
        pass
    # 2) Пробуем онлайн синхронно (без aiohttp, чтобы не лезть в цикл событий)
    try:
        r = requests.get(CBR_URL, timeout=5)
        data = r.json()  # у requests всё равно на mimetype
        rate = float(data['Valute']['USD']['Value'])
    except Exception:
        pass
    return int(round(amount * rate))



def get_pay_methods(order_id, rub_amount, dollar_amount, user_id, for_device=False):
    """Описание функции get_pay_methods."""
    url_payment_freekassa = create_payment_freekassa(order_id, rub_amount)
    url_payment_streampay = create_payment_streampay(order_id, rub_amount, user_id)
    url_payment_yookassa = create_payment_yookassa(order_id, rub_amount, for_device)
    url_payment_cryptomus = create_payment_cryptomus(order_id, dollar_amount)
    pay_methods = [
        {"name": "Банковская карта", "url": url_payment_yookassa, "in_browser": True},
    ]
    if url_payment_streampay:
        pay_methods.append(
            {"name": "Оплата переводом", "url": url_payment_streampay}
        )
    pay_methods.append(
        {"name": "Криптовалюта", "url": url_payment_cryptomus}
    )
    # pay_methods.append(
    #     {"name": "Другие способы", "url": url_payment_freekassa}
    # )
    return pay_methods


# Cryptomus
def generate_headers(data: str) -> dict[str, str]:
    """Описание функции generate_headers."""
    sign = hashlib.md5(
        (base64.b64encode(data.encode("utf-8")).decode("utf-8") + API_KEY).encode("utf-8")
    ).hexdigest()

    return {"merchant": MERCHANT_UUID, "sign": sign, "Content-Type": "application/json"}


def create_payment_yookassa(order_id, amount, for_device):
    """Описание функции create_payment_yookassa."""
    data = {
        "amount": {
            "value": amount,
            "currency": "RUB"
        },
        "capture": True,
        "confirmation": {
            "type": "redirect",
            "return_url": f"https://t.me/dubvpnbot"
        },
        "receipt": {
            "items": [{
                "description": "Аренда сервера",
                "amount": {"value": amount, "currency": "RUB"},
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

    if for_device:
        data["save_payment_method"] = True
    payment = Payment.create(data)
    return payment.confirmation.confirmation_url


def create_payment_cryptomus(order_id: int, amount: float, currency: str = "USD") -> str:
    """Описание функции create_payment_cryptomus."""
    payload = json.dumps({
        "amount": f"{amount:.2f}",
        "order_id": f"ORDER-{order_id}",
        "currency": currency,
        "lifetime": 3600,
        "url_callback": callback_url  # Вебхук для проверки платежа
    })

    try:
        response = requests.post(
            "https://api.heleket.com/v1/payment",
            data=payload,
            headers=generate_headers(payload),
            timeout=5
        )
        response_data = response.json()

        if response.status_code == 200 and "result" in response_data:
            payment_url = response_data["result"]["url"]
            print(payment_url)  # Отображение ссылки
            return payment_url

        print(f"[ERROR] Failed to create payment. Response: {response_data}")
        return None

    except Exception as e:
        print(f"[ERROR] Failed to create Cryptomus payment: {e}")
        return None


def create_payment_streampay(order_id, amount, user_id):
    """Описание функции create_payment_streampay."""
    req_content = json.dumps(dict(
        store_id=391,  # integer
        customer=str(user_id),  # string
        external_id=str(order_id),  # string
        description=str(order_id),  # string
        system_currency="USDT",  # string
        payment_type=1,  # integer
        currency="RUB",  # string
        amount=amount,  # float
    ))
    to_sign = req_content.encode('utf-8') + bytes(datetime.utcnow().strftime('%Y%m%d:%H%M'), 'ascii')
    signature = binascii.hexlify(
        crypto_sign(to_sign, binascii.unhexlify(streampay_api_key))[:crypto_sign_BYTES])
    headers = {
        'Content-Type': 'application/json',
        'Signature': signature
    }
    res = requests.post("https://api.streampay.org/api/payment/create", data=req_content, headers=headers, timeout=5)
    data = res.json()
    if res.json()["data"] is None:
        return None
    return res.json()["data"]["pay_url"]


def create_payment_yoomoney(order_id, amount):
    """Описание функции create_payment_yoomoney."""
    quickpay = Quickpay(
        receiver="4100118686360890",
        quickpay_form="shop",
        targets="Sponsor this project",
        paymentType="SB",
        sum=amount,
        label=str(order_id)
    )
    return quickpay.base_url


def create_payment_lava(order_id, amount):
    """Описание функции create_payment_lava."""
    endpoint = "https://api.lava.ru/business/invoice/create"
    payload = {
        "shopId": shop_id_lava,
        "sum": amount,
        "orderId": "s" + str(order_id),
    }
    jsonStr = json.dumps(payload).encode()
    sign = hmac.new(bytes(api_key_lava, 'UTF-8'), jsonStr, hashlib.sha256).hexdigest()
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Signature": sign
    }
    response = requests.post(url=endpoint, headers=headers, json=payload, timeout=5)
    if response.ok:
        return response.json().get("data").get("url")


def create_payment_freekassa(order_id, amount):
    """Описание функции create_payment_freekassa."""
    md5 = hashlib.md5()
    md5.update(
        f'{freekassa_shop_id}:{amount}:{freekassa_secret1}:RUB:{order_id}'.encode('utf-8'))
    pwd = md5.hexdigest()
    pay_url = f"https://pay.freekassa.com/?m={freekassa_shop_id}&oa={amount}&currency=RUB&o={order_id}&s={pwd}"
    return pay_url


def withdraw_to_phone(amount, phone, bank_id):
    """Описание функции withdraw_to_phone."""
    with open('/var/cache/cbr/daily_json.js') as data_file:
        data = json.load(data_file)
    rub_amount = int(float(amount) * float(data['Valute']['USD']['Value']))
    payload = {
        "amount": float(rub_amount),
        "currency_id": 1,
        "payment_system_id": 5,
        "fee_from_balance": 1,
        "account": phone,
        "fields": {"sbp_bank_id": bank_id},
        "idempotence_key": str(datetime.now().timestamp())
    }

    json_data = json.dumps(payload)
    print(json_data)
    text_to_hash = json_data + fkwallet_api_key
    print(text_to_hash)
    signature = hashlib.sha256(text_to_hash.encode()).hexdigest()
    headers = {
        "Authorization": "Bearer " + signature,
        "Content-Type": "application/json",
    }

    print(headers)
    response = requests.post("https://api.fkwallet.io/v1/07328f43a4be42ed666fd6cd8716fffd/withdrawal", json=payload,
                             headers=headers, timeout=5)
    print(response.status_code)
    print(response.content)
    return response.json()


async def create_pay_week_one_rub(bot, user_id, mailing_id):
    """Описание функции create_pay_week_one_rub."""
    order = await db.add_order(user_id=user_id, order_type="device", price=0, days=7)
    order_id = order["order_id"]
    await db.set_order_fields(order_id, {"mailing_id": mailing_id})
    pay_methods = [
        {"name": "Банковская карта",
         "url": create_payment_yookassa(order_id, 1, True),
         "in_browser": True},
    ]

    await bot.send_message(user_id, f"""💰 Сумма: 1₽ 

Оплачивая, вы соглашаетесь <a href='https://telegra.ph/Polzovatelskoe-soglashenie-v-GreenVPN-01-20'><u>условиями пользования</u></a>""",
                           reply_markup=user_kb.get_pay(pay_methods, "device", order_id),
                           disable_web_page_preview=True)


async def create_pay(bot, user_id, amount, order_type, days=None, tariff: str = "base"):
    """
    Создаёт заказ и отправляет пользователю варианты оплаты.

    Параметры:
      - amount (float): сумма в USD (как и было в проекте).
      - order_type (str): тип заказа ("device" и т.п.).
      - days (int | None): срок подписки/аренды в днях.
      - tariff (str): тариф.

    Логика:
      1) Создаём заказ в БД.
      2) Получаем курс USD→RUB через CBR (с фолбэком на фикс, чтобы не падать).
      3) Считаем rub_amount (для платёжек в рублях) и dollar_amount (для крипты и т.п.).
      4) Собираем pay_methods и отправляем сообщение с клавиатурой.
    """
    # 1) Создание заказа
    order = await db.add_order(
        user_id=user_id,
        order_type=order_type,
        price=amount,
        days=days,
        tariff=tariff,
    )
    order_id = order["order_id"]

    log_user_action(
        user_id,
        "order_created",
        {
            "order_id": order_id,
            "order_type": order_type,
            "days": days,
            "tariff": tariff,
            "amount_usd": amount,
        },
    )
    log_bot_event(
        "order_created",
        tg_id=user_id,
        data={
            "order_id": order_id,
            "order_type": order_type,
            "days": days,
            "tariff": tariff,
            "amount_usd": amount,
        },
        source="telegram",
    )

    # 2) Курс USD→RUB через ЦБ (без жёсткого файла /var/cache/cbr/daily_json.js)
    try:
        usd_rate = await get_currency_rate("USD")   # например, 98.12
    except Exception as error:
        # Если ЦБ недоступен / сеть легла — не валим оплату.
        # Можно поставить любой безопасный дефолт, чтобы UX не страдал.
        usd_rate = 100.0
        log_error(
            "cbr_rate_fetch_failed",
            tg_id=user_id,
            data={"order_id": order_id, "fallback_rate": usd_rate},
            source="telegram",
            exc=error,
        )

    # 3) Пересчёт сумм
    dollar_amount = float(order["price"])
    rub_amount = int(round(dollar_amount * float(usd_rate)))

    # 4) Варианты оплаты и сообщение пользователю
    pay_methods = pay_utils.get_pay_methods(
        order_id=order_id,
        rub_amount=rub_amount,
        dollar_amount=dollar_amount,
        user_id=user_id,
        for_device=(order_type == "device"),
    )

    await bot.send_message(
        user_id,
        f"""💰 Сумма: {amount}$ 

Оплачивая, вы соглашаетесь <a href='https://telegra.ph/Polzovatelskoe-soglashenie-v-GreenVPN-01-20'><u>условиями пользования</u></a>""",
        reply_markup=user_kb.get_pay(pay_methods, order_type, order_id),
        disable_web_page_preview=True,
    )

async def pay_process(bot: Bot, order_id: int, marzban, yookassa_payment_method=None):
    """
    Универсальная обработка успешной оплаты (FreeKassa, YooKassa, Cryptomus и др.)
    Создаёт/продлевает VPN и гарантирует запись в devices.
    """
    order = await db.get_order(order_id)
    if not order:
        await bot.send_message(CODER, f"⚠️ Не найден order_id={order_id}")
        log_error(
            "order_not_found",
            data={"order_id": order_id},
            source="system",
        )
        return

    user_id = order["user_id"]
    tariff = order["tariff"] or "base"
    days = order["days"]
    order_type = order["order_type"]

    # ✅ Создаём/продлеваем доступ
    await create_user_vpn(
        bot=bot,
        user_id=user_id,
        marzban=marzban,
        days=days,
        is_free=(order_type == "trial"),
        promo_id=None,
        yookassa_payment_method=yookassa_payment_method,
        tariff=tariff
    )

    # 🧩 Страховка — проверим наличие устройства и добавим, если нет
    devices = await get_devices_by_user_id(user_id)
    if not devices:
        free = await get_free_server()
        if free and free.get("server_id"):
            await add_device(
                user_id=user_id,
                server_id=int(free["server_id"]),
                end_time=None,  # end_time необязателен, можно подставить позже при апдейте
                promo_id=None,
                is_free=(order_type == "trial"),
                yookassa_payment_method=yookassa_payment_method
            )
            await bot.send_message(
                CODER,
                f"✅ Auto-added device для user_id={user_id}, order_id={order_id}"
            )
            log_bot_event(
                "device_auto_added",
                tg_id=user_id,
                data={"order_id": order_id, "server_id": free.get("server_id")},
                source="system",
            )
        else:
            await bot.send_message(
                CODER,
                f"⚠️ Нет свободных серверов для auto-add user_id={user_id}"
            )
            log_error(
                "no_free_servers",
                tg_id=user_id,
                data={"order_id": order_id},
                source="system",
            )

    # ✅ Отмечаем заказ как оплаченный
    await db.set_is_paid(order_id, True, payment_system="auto")
    log_bot_event(
        "order_paid",
        tg_id=user_id,
        data={"order_id": order_id, "payment_system": "auto", "order_type": order_type},
        source="system",
    )
