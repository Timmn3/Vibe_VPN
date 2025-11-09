"""Синхронизация сроков действия подписок между базой данных и Marzban."""

import asyncio
import logging
from datetime import datetime

from marzban import UserModify

import database as db
from core.config_parser import marzban_user_prefix
from core.create_marzban import marzban_obj
from utils.user_vpn import get_marzban_username


# Настройка логирования
def setup_logging():
    """Настроить вывод логов для контроля корректности синхронизации."""

    log_filename = f"logs/time_consistency_{datetime.now().strftime('%Y%m%d')}.log"

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_filename, encoding='utf-8'),
            logging.StreamHandler()  # Дублирование в консоль
        ]
    )
    return logging.getLogger(__name__)


async def main():
    """
    Сверить даты истечения подписок в БД и Marzban и обновить данные при расхождениях.
    Сначала собирает все записи из Marzban, затем поочерёдно проверяет пользователей.
    """
    logger = setup_logging()
    logger.info("Начало работы скрипта")

    try:
        marzban_users_total = await marzban_obj["api"].get_users(
            limit=1,
            token=await marzban_obj["token"].get_token()
        )
        logger.info(f"Всего пользователей Marzban: {marzban_users_total.total}")

        user_vpns = await db.get_user_vpn_no_expired_sub_time()
        logger.info(f"Получено пользователей из БД: {len(user_vpns)}")

        marzban_users = {}
        logger.info("Начало загрузки пользователей Marzban")

        for i in range(0, marzban_users_total.total, 1500):
            logger.info(f"Обработка offset: {i}")
            tmp_marzban_users = await marzban_obj["api"].get_users(
                limit=1500,
                offset=i,
                sort="username",
                token=await marzban_obj["token"].get_token()
            )
            for user in tmp_marzban_users.users:
                marzban_users[user.username] = user.expire
            await asyncio.sleep(0.1)

        logger.info(f"Загружено пользователей Marzban: {len(marzban_users)}")

        updated_count = 0
        for user in user_vpns:
            marzban_username = get_marzban_username(user["user_id"], user["tariff"])
            expire = int(user["end_time"].timestamp())
            marzban_expire = marzban_users.get(marzban_username, 0)

            if expire != marzban_expire and marzban_expire != 0:
                logger.warning(
                    f"Несоответствие времени для user_id={user['user_id']}: "
                    f"БД={expire}, Marzban={marzban_expire}"
                )

                try:
                    await marzban_obj["api"].modify_user(
                        username=marzban_username,
                        user=UserModify(expire=expire),
                        token=await marzban_obj["token"].get_token()
                    )
                    updated_count += 1
                    logger.info(f"Успешно обновлен пользователь {marzban_username}")
                except Exception as e:
                    logger.error(f"Ошибка при обновлении {marzban_username}: {e}")

        logger.info(f"Обновлено пользователей: {updated_count}")
        logger.info("Скрипт завершен успешно")

    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
        raise


if __name__ == '__main__':
    asyncio.run(main())