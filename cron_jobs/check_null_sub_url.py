"""Создание или восстановление ссылок подписок для пользователей без актуального URL."""

import asyncio
import logging
from datetime import datetime
from utils.inbounds import pick_inbound_tag_by_db
from core.config_parser import vless_tags
from marzban import UserModify, UserCreate, ProxySettings
import httpx
import database as db
from core.config_parser import marzban_user_prefix
from core.create_marzban import marzban_obj
from utils.user_vpn import get_marzban_username


# Настройка логирования
def setup_logging():
    """Настроить логирование в файл и консоль для отслеживания работы скрипта."""

    log_filename = f"logs/check_null_sub_url_{datetime.now().strftime('%Y%m%d')}.log"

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
    Найти пользователей без ссылки подписки и создать её через Marzban.
    При необходимости пользователи создаются заново с подходящими inbound-тегами.
    """
    logger = setup_logging()
    logger.info("Начало работы скрипта")

    try:
        user_vpns = await db.get_user_vpn_with_null_sub_url()
        logger.info(f"Получено пользователей из БД: {len(user_vpns)}")

        for user_vpn in user_vpns:
            marzban_username = get_marzban_username(user_vpn["user_id"], user_vpn["tariff"])
            expire = int(user_vpn["end_time"].timestamp())
            marzban_user = None
            try:
                marzban_user = await marzban_obj["api"].get_user(marzban_username, token=await marzban_obj["token"].get_token())
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 404:
                    try:

                        tag = await pick_inbound_tag_by_db()
                        if not tag:
                            tag = list(vless_tags.values())[0]  # Резервный тег, если данные БД пусты

                        new_user = UserCreate(
                            username=marzban_username,
                            proxies={"vless": ProxySettings(flow="xtls-rprx-vision")},
                            inbounds={'vless': [tag]},
                            expire=expire
                        )

                        marzban_user = await marzban_obj["api"].add_user(user=new_user,
                                                                         token=await marzban_obj["token"].get_token())
                    except Exception as e:
                        logger.error(f"Ошибка при создании пользователя {marzban_username}: {e}")
            if marzban_user:
                await db.set_subscription_url(user_vpn["user_id"],user_vpn["tariff"], marzban_user.subscription_url)
        logger.info("Скрипт завершен успешно")

    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
        raise


if __name__ == '__main__':
    asyncio.run(main())