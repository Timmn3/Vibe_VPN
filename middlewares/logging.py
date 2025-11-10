"""Middleware для протоколирования действий пользователей."""

from __future__ import annotations

from aiogram.dispatcher.middlewares import BaseMiddleware
from aiogram.types import (
    CallbackQuery,
    InlineQuery,
    Message,
    PreCheckoutQuery,
    ShippingQuery,
    Update,
)

from core.logging_config import log_user_action

MAX_TEXT_LENGTH = 256


def _shorten(text: str) -> str:
    if len(text) <= MAX_TEXT_LENGTH:
        return text
    return text[: MAX_TEXT_LENGTH - 1] + "…"


def _message_event(message: Message) -> tuple[int | None, str, dict]:
    tg_id = message.from_user.id if message.from_user else None
    data: dict = {
        "message_id": message.message_id,
        "chat_type": message.chat.type if message.chat else None,
    }

    if message.text:
        if message.text.startswith("/"):
            command = message.text.split()[0]
            event = f"command:{command}"
        else:
            event = "message:text"
            data["text"] = _shorten(message.text)
    elif message.successful_payment:
        event = "message:payment"
        data.update(
            {
                "provider": message.successful_payment.provider_payment_charge_id,
                "currency": message.successful_payment.currency,
                "total_amount": message.successful_payment.total_amount,
            }
        )
    elif message.contact:
        event = "message:contact"
    elif message.photo:
        event = "message:photo"
    else:
        event = f"message:{message.content_type}"

    return tg_id, event, data


def _callback_event(callback: CallbackQuery) -> tuple[int | None, str, dict]:
    tg_id = callback.from_user.id if callback.from_user else None
    event = f"callback:{_shorten(callback.data) if callback.data else 'empty'}"
    data = {
        "message_id": callback.message.message_id if callback.message else None,
        "callback_id": callback.id,
    }
    if callback.message and callback.message.chat:
        data["chat_type"] = callback.message.chat.type
    return tg_id, event, data


def _inline_event(inline: InlineQuery) -> tuple[int | None, str, dict]:
    tg_id = inline.from_user.id if inline.from_user else None
    event = "inline_query"
    data = {"query": _shorten(inline.query)}
    return tg_id, event, data


def _shipping_event(shipping: ShippingQuery) -> tuple[int | None, str, dict]:
    tg_id = shipping.from_user.id if shipping.from_user else None
    event = "shipping_query"
    data = {"invoice_payload": shipping.invoice_payload}
    return tg_id, event, data


def _pre_checkout_event(pre_checkout: PreCheckoutQuery) -> tuple[int | None, str, dict]:
    tg_id = pre_checkout.from_user.id if pre_checkout.from_user else None
    event = "pre_checkout_query"
    data = {"invoice_payload": pre_checkout.invoice_payload}
    return tg_id, event, data


class UserActionLoggingMiddleware(BaseMiddleware):
    """Пишет действия пользователя в ``logs/actions`` для каждого апдейта."""

    async def on_pre_process_update(self, update: Update, data: dict) -> None:  # type: ignore[override]
        if update.message:
            tg_id, event, details = _message_event(update.message)
        elif update.edited_message:
            tg_id, event, details = _message_event(update.edited_message)
            event = event.replace("message", "edited_message", 1)
        elif update.callback_query:
            tg_id, event, details = _callback_event(update.callback_query)
        elif update.inline_query:
            tg_id, event, details = _inline_event(update.inline_query)
        elif update.shipping_query:
            tg_id, event, details = _shipping_event(update.shipping_query)
        elif update.pre_checkout_query:
            tg_id, event, details = _pre_checkout_event(update.pre_checkout_query)
        else:
            return

        log_user_action(tg_id, event, details, source="telegram")
