"""Модуль mailing_worker содержит служебные функции приложения."""

# mailing_worker.py — прямой режим рассылки без NATS
from __future__ import annotations

import asyncio
import logging
from typing import Iterable, List, Optional, Dict

import aiogram.utils.exceptions
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

import database as db  # используем готовые выборки пользователей из БД

# === НАСТРОЙКА РАССЫЛКИ ===
# Кого рассылать: "all" | "with_vpn" | "without_vpn" | "list"
COHORT: str = "all"

# Если COHORT == "list" — перечисли ID пользователей ниже
USER_IDS: List[int] = [
    # 123, 456
]

# Текст сообщения
TEXT: str = (
    "🔥 Пример рассылки без NATS.\n"
    "Это просто текстовый блок. Можно добавить кнопку или фото."
)

# Необязательная картинка (file_id). Оставь None, если не нужно.
PHOTO_FILE_ID: Optional[str] = None
# Пример: "AgACAgIAAxkBA..."  (смотри print_file_id.py)

# Необязательная кнопка:
BUTTON: Optional[Dict[str, str]] = {
    # Примеры:
    # {"type": "link", "text": "Открыть сайт", "url": "https://example.com"}
    # {"type": "callback", "text": "Купить за 1₽", "data": "start_week_one_rub"}
    # Или None — без кнопки
    "type": "link",
    "text": "Открыть сайт",
    "url": "https://example.com",
}

# Каким ботом слать:
USE_SUPPORT_BOT: bool = False  # True — слать ботом поддержки из settings.ini

# === ЛОГИ ===
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def build_keyboard() -> Optional[InlineKeyboardMarkup]:
    """Описание функции build_keyboard."""
    if not BUTTON:
        return None
    kb = InlineKeyboardMarkup()
    if BUTTON.get("type") == "link":
        kb.add(InlineKeyboardButton(text=BUTTON["text"], url=BUTTON["url"]))
    elif BUTTON.get("type") == "callback":
        kb.add(InlineKeyboardButton(text=BUTTON["text"], callback_data=BUTTON["data"]))
    return kb


async def load_cohort() -> List[int]:
    """
    Загружает список user_id согласно COHORT.
    Используются готовые запросы к БД:
      - get_users_without_block() — все незаблокированные
      - get_users_with_vpn()     — у кого есть активный VPN
      - get_users_without_vpn()  — у кого нет активного VPN
    """
    if COHORT == "list":
        return list(dict.fromkeys(USER_IDS))  # уникализируем, сохраняем порядок

    if COHORT == "with_vpn":
        rows = await db.get_users_with_vpn()
        return [r["user_id"] for r in rows]

    if COHORT == "without_vpn":
        rows = await db.get_users_without_vpn()
        return [r["user_id"] for r in rows]

    # default: all
    rows = await db.get_users_without_block()
    return [r["user_id"] for r in rows]


async def send_batch(bot: Bot, user_ids: Iterable[int]) -> tuple[int, int]:
    """Описание функции send_batch."""
    sent = 0
    failed = 0
    kb = build_keyboard()

    for uid in user_ids:
        try:
            if PHOTO_FILE_ID:
                await bot.send_photo(uid, PHOTO_FILE_ID, caption=TEXT, reply_markup=kb)
            else:
                await bot.send_message(uid, TEXT, reply_markup=kb)
            sent += 1
        except (aiogram.utils.exceptions.BotBlocked,
                aiogram.utils.exceptions.UserDeactivated,
                aiogram.utils.exceptions.ChatNotFound):
            failed += 1
        except Exception as e:
            logging.error(f"Send error to {uid}: {e}")
            failed += 1

        # лёгкая пауза, чтобы не упереться в лимиты
        await asyncio.sleep(0.05)

    return sent, failed


async def main():
    # Инициализация бота
    """Описание функции main."""
    if USE_SUPPORT_BOT:
        from core.config_parser import token_support_bot  # settings.ini
        bot = Bot(token=token_support_bot, parse_mode="HTML")
    else:
        # используем основного бота из проекта
        from core.create_bot import bot  # уже сконфигурированный бот
        # Важно: этот bot создаётся в create_bot.py и шарится приложением

    # Загрузка когорты
    user_ids = await load_cohort()
    logging.info(f"К рассылке пользователей: {len(user_ids)}")

    # Отправка
    sent, failed = await send_batch(bot, user_ids)
    logging.info(f"Готово. Успешно: {sent}, ошибок: {failed}")

    # Закрыть сессию, если создавали локально
    if USE_SUPPORT_BOT:
        session = await bot.get_session()
        await session.close()


if __name__ == "__main__":
    asyncio.run(main())
