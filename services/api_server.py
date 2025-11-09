"""Модуль api_server содержит служебные функции приложения."""

import base64
import hashlib
import json

import uvicorn
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel

import database as db
from core.config_parser import cryptomus_secret1
from core.create_bot import bot
from core.create_marzban import marzban_obj
from utils import pay as pay_utils

app = FastAPI()


class LavaWebhook(BaseModel):
    """Описание класса LavaWebhook."""
    order_id: str
    status: str


class PayOKWebhook(BaseModel):
    """Описание класса PayOKWebhook."""
    payment_id: str
    amount: float


@app.get('/api/pay/freekassa')
async def check_pay_freekassa(MERCHANT_ORDER_ID):
    """Описание функции check_pay_freekassa."""
    await pay_utils.pay_process(bot, int(MERCHANT_ORDER_ID), marzban_obj)
    return 'YES'


@app.post('/api/pay/yookassa')
async def yookassa_request(request: Request):
    """Описание функции yookassa_request."""
    data = await request.json()
    print(data)
    order_id = int(float(data["object"]["metadata"]["order_id"]))
    if data["event"] == "payment.canceled" and data["object"]["cancellation_details"]["reason"] == "insufficient_funds":
        order = await db.get_order(order_id)
        if order["order_type"] == "extend":
            await db.set_yokassa_payment_method(order["user_id"], None, tariff=order["tariff"])
    if data["event"] != "payment.succeeded":
        raise HTTPException(200)

    payment_method = data["object"]["payment_method"]
    if payment_method["saved"]:
        yookassa_payment_method = payment_method["id"]
    else:
        yookassa_payment_method = None
    await pay_utils.pay_process(bot, order_id, marzban_obj, yookassa_payment_method=yookassa_payment_method)
    return 200


@app.post('/api/pay/streampay')
async def check_pay_streampay(request: Request):
    """Описание функции check_pay_streampay."""
    data = await request.json()
    print(data)
    if data["status"] != "success":
        raise HTTPException(200)
    order_id = int(data["external_id"])
    await pay_utils.pay_process(bot, order_id, marzban_obj)
    raise HTTPException(200)


@app.post('/api/pay/cryptomus')
async def check_pay_cryptomus(request: Request):
    """Описание функции check_pay_cryptomus."""
    data = await request.json()
    print(data)
    required_fields = ["sign", "order_id", "status", "amount"]
    for field in required_fields:
        if field not in data:
            raise HTTPException(400, detail=f"Missing required field: {field}")

    received_sign = data.pop("sign")

    data_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    generated_sign = hashlib.md5(
        (base64.b64encode(data_str.encode("utf-8")).decode("utf-8") + cryptomus_secret1).encode("utf-8")
    ).hexdigest()

    # if received_sign != generated_sign:
    #     raise HTTPException(400, detail="Invalid sign")

    status = data.get("status")
    if status not in ("paid", "paid_over"):
        return {"status": "ignored", "detail": f"Payment not completed. Status: {status}"}

    order_id = int(data["order_id"].split("-")[1])

    if status == "paid_over":
        plus_amount = float(data['payment_amount_usd']) - float(data['amount'])
        order = await db.get_order(order_id)
        await db.update_user_balance(order["user_id"], plus_amount)

    await pay_utils.pay_process(bot, order_id, marzban_obj)

    return {"status": "ok"}


@app.post('/api/payout/cryptomus')
async def check_payout_cryptomus(request: Request):
    """Описание функции check_payout_cryptomus."""
    data = await request.json()
    print(f"[DEBUG] Received Payload: {data}")

    status = data.get("status")
    commission = float(data.get("commission", 0))
    amount = float(data.get("amount", 0))

    if status is None or commission is None or amount == 0:
        raise HTTPException(400, detail="Missing required fields in the payment notification")

    amount_after_commission = amount - commission

    print(
        f"[INFO] Payment received: Status: {status}, Commission: {commission}, Amount: {amount}, Amount after commission: {amount_after_commission}")

    if status != "paid":
        print(f"[INFO] Payment not completed. Status: {status}")
        return {"status": "ignored", "detail": f"Payment not completed. Status: {status}"}

    return {
        "status": "ok",
        "commission": commission,
        "amount_after_commission": amount_after_commission
    }


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=9101, log_level="info")
