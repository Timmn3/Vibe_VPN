"""Модуль user_vpn содержит служебные функции приложения."""

from typing import Optional

import httpx
from aiogram import Bot
from aiogram.types import Message
from aiogram.utils.exceptions import (
    BadRequest,
    MessageCantBeDeleted,
    MessageToDeleteNotFound,
)
from marzban import ProxySettings, UserCreate, UserModify

from database import get_devices_by_user_id, get_free_server, add_device
from utils.inbounds import pick_inbound_tag_by_db
import database as db
from core.config_parser import FileIDs, marzban_user_prefix, CODER, vless_tags
from core.logging_config import log_bot_event, log_error, log_user_action
from keyboards import user as user_kb
from utils import time_funcs

instructions = {
    "ios": {
        "app_url": "https://apps.apple.com/ru/app/streisand/id6450534064?l=en-GB"
    },
    "android": {
        "app_url": "https://play.google.com/store/apps/details?id=com.happproxy"
    },
    "huawei": {
        "app_url": "https://github.com/Happ-proxy/happ-android/releases/latest/download/Happ.apk"
    },
    "androidtv": {
        "android_app_url": "https://play.google.com/store/apps/details?id=tech.simha.androidtvremote&hl=en_US",
        "ios_app_url": "https://apps.apple.com/ru/app/remote-for-android-tv/id1668755298"
    }
}


def get_marzban_username(user_id, tariff):
    """Описание функции get_marzban_username."""
    if tariff == 'base':
        return marzban_user_prefix + str(user_id)
    elif tariff.startswith('corporate'):
        return tariff + str(user_id)


async def create_user_vpn(
    bot: Bot,
    user_id,
    marzban,
    days,
    is_free: bool = False,
    promo_id=None,
    yookassa_payment_method=None,
    tariff: str = 'base',
    message_to_delete: Optional[Message] = None,
):
    """
    Создание (или продление) доступа пользователю в Marzban с одновременной
    автозаписью в таблицу devices (привязка к наименее загруженному активному серверу).

    Шаги:
      1) Проверяем, нет ли уже активного тарифа в user_vpn.
      2) Если нет — создаём user_vpn и пользователя в Marzban.
      3) 🔥 Гарантируем, что есть device для этого пользователя:
         - выбираем свободный сервер через get_free_server()
         - пишем запись в devices (add_device)
    """
    user_vpn = await db.get_user_vpn_by_tariff(user_id, tariff)

    end_time = time_funcs.get_now(10000)
    expire = int(end_time.timestamp())
    marzban_username = get_marzban_username(user_id, tariff)

    if user_vpn:
        # Если тариф уже есть — просто продлеваем срок в Marzban (как и раньше),
        # а в devices будем добивать на этапе оплаты (следующий шаг).
        try:
            await marzban["api"].modify_user(
                username=marzban_username,
                user=UserModify(expire=expire),
                token=await marzban["token"].get_token()
            )
        except Exception as e:
            # Сообщаем разработчику, как в твоём коде
            await bot.send_message(CODER, str(e))
            log_error(
                "marzban_modify_failed",
                tg_id=user_id,
                data={"tariff": tariff, "username": marzban_username},
                source="system",
                exc=e,
            )
        log_user_action(
            user_id,
            "vpn_already_active",
            {"tariff": tariff},
            source="system",
        )
        log_bot_event(
            "vpn_extend_skipped",
            tg_id=user_id,
            data={"tariff": tariff},
        )
        return await bot.send_message(user_id, "У вас уже есть активный тариф.")
    else:
        # 1) Записываем выданный доступ в user_vpn
        await db.add_user_vpn(
            user_id=user_id,
            end_time=end_time,
            is_free=is_free,
            promo_id=promo_id,
            yookassa_payment_method=yookassa_payment_method,
            tariff=tariff
        )
        log_bot_event(
            "user_vpn_record_created",
            tg_id=user_id,
            data={"tariff": tariff, "is_free": is_free, "promo_id": promo_id},
        )

        # 2) Подбираем inbound tag и создаём/продлеваем пользователя в Marzban
        tag = await pick_inbound_tag_by_db()  # у тебя эта функция уже используется
        if not tag:
            tag = list(vless_tags.values())[0]

        new_user = UserCreate(
            username=marzban_username,
            proxies={"vless": ProxySettings(flow="xtls-rprx-vision")},
            inbounds={'vless': [tag]},
            expire=expire
        )
        await db.set_inbound_tag(user_id, tariff, tag)

        try:
            marzban_user = await marzban["api"].add_user(
                user=new_user,
                token=await marzban["token"].get_token()
            )
        except httpx.HTTPStatusError:
            # Если уже есть — продлеваем
            await marzban["api"].modify_user(
                username=marzban_username,
                user=UserModify(expire=expire),
                token=await marzban["token"].get_token()
            )
            marzban_user = await marzban["api"].get_user(
                username=marzban_username,
                token=await marzban["token"].get_token()
            )
            await db.set_subscription_url(user_id, tariff, marzban_user.subscription_url)
        else:
            await db.set_subscription_url(user_id, tariff, marzban_user.subscription_url)
        log_bot_event(
            "marzban_user_updated",
            tg_id=user_id,
            data={"tariff": tariff, "username": marzban_username},
        )

        # 3) 🔥 Гарантированная автозапись в devices (идемпотентно)
        # Если у пользователя уже есть device — не дублируем.
        existing = await get_devices_by_user_id(user_id)
        if not existing:
            free = await get_free_server()
            if free and free.get("server_id") is not None:
                await add_device(
                    user_id=user_id,
                    server_id=int(free["server_id"]),
                    end_time=end_time,
                    promo_id=promo_id,  # промо может быть None — это ок
                    is_free=is_free,
                    yookassa_payment_method=yookassa_payment_method
                )
            else:
                # Если вдруг нет свободных серверов — не падаем, просто уведомляем админа.
                await bot.send_message(
                    CODER,
                    f"[WARN] Нет свободных активных серверов для user_id={user_id} при первичной выдаче."
                )
                log_error(
                    "no_free_servers_initial",
                    tg_id=user_id,
                    data={"tariff": tariff},
                    source="system",
                )

    user_vpn_record = await db.get_user_vpn_by_tariff(user_id, tariff)
    subscription_url = None
    has_auto_renewal = False
    if user_vpn_record:
        subscription_url = user_vpn_record["subscription_url"]
        has_auto_renewal = bool(user_vpn_record["yookassa_payment_method"])

    if tariff == "base":
        plan_description = "Личный VPN: рассчитан на 1 пользователя⤵️"
    elif tariff and tariff.startswith("corporate"):
        try:
            users_limit = tariff.split("_")[1]
        except IndexError:
            users_limit = None
        if users_limit:
            plan_description = f"Корпоративный VPN: рассчитан до {users_limit} пользователей⤵️"
        else:
            plan_description = "Корпоративный VPN⤵️"
    else:
        plan_description = "VPN доступ⤵️"

    caption_lines = [
        f"🆔{user_id}",
        "VPN активен ✅",
        "",
        plan_description
    ]

    if subscription_url:
        caption_lines.append(subscription_url)

    await bot.send_message(
        user_id,
        text="\n".join(caption_lines),
        reply_markup=user_kb.get_account(has_auto_renewal)
    )
    log_user_action(
        user_id,
        "vpn_ready",
        {
            "tariff": tariff,
            "subscription_url": subscription_url,
            "has_auto_renewal": has_auto_renewal,
        },
        source="system",
    )

    if message_to_delete:
        try:
            await message_to_delete.delete()
        except (MessageCantBeDeleted, MessageToDeleteNotFound, BadRequest):
            pass
