# block_worker.py — версия без NATS
# Проверяет пользователей на блокировку бота и помечает их в БД.
# Логика: идём по списку незаблокированных, пробуем отправить "typing".
# Если ловим BotBlocked / UserDeactivated / ChatNotFound — отмечаем как заблокированных.
# Работает батчами, чтобы не упираться в лимиты Telegram.

from __future__ import annotations

import asyncio
import logging
from typing import Iterable, List

import aiogram.utils.exceptions
from core.create_bot import bot
import database as db

# === НАСТРОЙКИ ===
BATCH_SIZE: int = 100           # сколько пользователей проверять в одном батче перед записью в БД
SLEEP_BETWEEN_USERS: float = 0.05  # пауза между запросами к Telegram
SLEEP_BETWEEN_BATCHES: float = 1.0 # пауза между батчами
LOOP_FOREVER: bool = False         # True — циклично крутить проверку; False — один проход и выход

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("block_worker")


async def fetch_candidates() -> List[int]:
    """
    Возвращает список user_id, которых нужно проверить.
    Берём только тех, кто ещё НЕ помечен как заблокированный.
    """
    rows = await db.get_users_without_block()  # есть в проекте
    return [r["user_id"] for r in rows]


async def check_one(user_id: int) -> bool:
    """
    Пробуем отправить "typing".
    :return: True, если пользователь заблокировал бота / недоступен. False — если всё ок.
    """
    try:
        await bot.send_chat_action(user_id, "typing")
        return False
    except (aiogram.utils.exceptions.BotBlocked,
            aiogram.utils.exceptions.UserDeactivated,
            aiogram.utils.exceptions.ChatNotFound):
        return True
    except Exception as e:
        # Любую другую ошибку трактуем как временную — не помечаем.
        log.warning(f"User {user_id}: transient send error: {e}")
        return False


async def process_once():
    user_ids = await fetch_candidates()
    total = len(user_ids)
    if total == 0:
        log.info("Нет пользователей для проверки (все уже помечены либо база пуста).")
        return

    log.info(f"Начинаю проверку {total} пользователей на блокировку…")

    to_block: List[str] = []
    checked = 0

    for uid in user_ids:
        blocked = await check_one(uid)
        checked += 1

        if blocked:
            to_block.append(str(uid))

        # батчевое сохранение
        if len(to_block) >= BATCH_SIZE:
            await db.set_is_blocked_many(to_block, True)
            log.info(f"Помечена пачка заблокированных: {len(to_block)} шт. Прогресс {checked}/{total}")
            to_block.clear()
            await asyncio.sleep(SLEEP_BETWEEN_BATCHES)

        await asyncio.sleep(SLEEP_BETWEEN_USERS)

    # хвост
    if to_block:
        await db.set_is_blocked_many(to_block, True)
        log.info(f"Помечен хвост заблокированных: {len(to_block)} шт.")

    log.info(f"Готово. Проверено: {checked}. Заблокированных: помечено.")


async def main():
    try:
        if LOOP_FOREVER:
            while True:
                await process_once()
                log.info("Ожидаю перед следующей итерацией…")
                await asyncio.sleep(60)
        else:
            await process_once()
    finally:
        # корректно закрываем сессию aiohttp у бота
        session = await bot.get_session()
        await session.close()


if __name__ == "__main__":
    asyncio.run(main())
