"""Модуль payout содержит служебные функции приложения."""

import hashlib
import base64
import json
import uuid
import requests
from core.config_parser import cryptomus_shop_id as MERCHANT_UUID, cryptomus_secret_payout1 as API_PAYOUT_KEY, callback_payout_url

def generate_payout_headers(data: str) -> dict[str, str]:
    """Описание функции generate_payout_headers."""
    sign = hashlib.md5(
        (base64.b64encode(data.encode("utf-8")).decode("utf-8") + API_PAYOUT_KEY).encode("utf-8")
    ).hexdigest()

    return {
        "merchant": MERCHANT_UUID,
        "sign": sign,
        "Content-Type": "application/json"
    }

def create_payout_cryptomus(user_id: int, amount: float, crypto_address: str, currency: str, network: str) -> dict:
    """Описание функции create_payout_cryptomus."""
    unique_order = uuid.uuid4().hex[:5]  
    order_id = f"PAYOUT-{user_id}-{unique_order}"

    payload = json.dumps({
        "amount": str(amount),
        "currency": currency,
        "network": network,
        "address": crypto_address,
        "is_subtract": False,
        "order_id": order_id,
        "url_callback": callback_payout_url
    })

    try:
        print(f"[DEBUG] Payout Payload: {payload}")
        response = requests.post(
            "https://api.heleket.com/v1/payout",
            data=payload,
            headers=generate_payout_headers(payload)
        )
        response_data = response.json()
        print(f"[DEBUG] Cryptomus Payout Response: {response_data}")

        # Проверка успешности ответа
        if response.status_code == 200 and response_data.get("state") == 0:
            print("[INFO] Payout successfully created.")
            return {"state": 0, "result": response_data["result"]}
        
        # Обработка ошибок
        error_message = response_data.get("message", "Неизвестная ошибка при создании выплаты")
        if response_data.get("state") == 1:
            if "Not enough funds" in error_message:
                error_message = "У нас недостаточно средств для выполнения выплаты."
            elif "The service was not found" in error_message:
                error_message = "Сервис не найден или не поддерживается."
            elif "You are forbidden" in error_message:
                error_message = "Выплата заблокирована, возможно из-за изменения пароля."
            elif "The currency was not found" in error_message:
                error_message = "Указанная валюта не поддерживается."
            elif "Wallet not found" in error_message:
                error_message = "Не найден кошелёк для выплаты."
            elif "The withdrawal amount is too small" in error_message:
                error_message = "Сумма вывода слишком мала."
            elif "Not found service to_currency" in error_message:
                error_message = "Не найдена служба для указанной валюты."
            elif "Error convert to_currency" in error_message:
                error_message = "Проблемы с конверсией валюты."
            elif "Minimum amount" in error_message:
                error_message = "Сумма выплаты меньше минимальной."
            elif "Maximum amount" in error_message:
                error_message = "Сумма выплаты превышает максимальную."
            elif "The terminal was not found" in error_message:
                error_message = "Проблемы с терминалом для выплаты."
            elif response_data.get("code") == 500:
                error_message = "Внутренняя ошибка сервера."

            print(f"[ERROR] Payout creation failed. Error message: {error_message}")
            return {"state": 1, "message": error_message}

        return {"state": 1, "message": error_message}
    
    except Exception as e:
        print(f"[ERROR] Exception occurred: {e}")
        return {"state": 1, "message": "Неизвестная ошибка при создании выплаты"}

