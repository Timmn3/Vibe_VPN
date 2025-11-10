"""Создание или восстановление ссылок подписок для пользователей без актуального URL."""

import asyncio
import logging

import database as db
import httpx
from core.config_parser import vless_tags
from core.create_marzban import marzban_obj
from core.logging_config import log_error, setup_logging
from marzban import ProxySettings, UserCreate
from utils.inbounds import pick_inbound_tag_by_db
from utils.user_vpn import get_marzban_username


setup_logging()
logger = logging.getLogger("cron.check_null_sub_url")


async def main():
    """
    Найти пользователей без ссылки подписки и создать её через Marzban.
    При необходимости пользователи создаются заново с подходящими inbound-тегами.
    """
    logger.info("Начало работы скрипта")

    try:
        user_vpns = await db.get_user_vpn_with_null_sub_url()
        logger.info(f"Получено пользователей из БД: {len(user_vpns)}")

        for user_vpn in user_vpns:
            marzban_username = get_marzban_username(user_vpn["user_id"], user_vpn["tariff"])
            expire = int(user_vpn["end_time"].timestamp())
            marzban_user = None
            try:
                marzban_user = await marzban_obj["api"].get_user(
                    marzban_username,
                    token=await marzban_obj["token"].get_token(),
                )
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

                        marzban_user = await marzban_obj["api"].add_user(
                            user=new_user,
                            token=await marzban_obj["token"].get_token(),
                        )
                    except Exception as e:
                        logger.error(
                            "Ошибка при создании пользователя %s: %s",
                            marzban_username,
                            e,
                            exc_info=True,
                        )
            if marzban_user:
                await db.set_subscription_url(
                    user_vpn["user_id"],
                    user_vpn["tariff"],
                    marzban_user.subscription_url,
                )
        logger.info("Скрипт завершен успешно")

    except Exception as e:
        log_error("check_null_sub_url_failed", exc=e, source="cron")
        raise


if __name__ == '__main__':
    asyncio.run(main())
