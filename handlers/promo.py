"""Модуль promo содержит служебные функции приложения."""

from datetime import timedelta, datetime

import aiogram.utils.exceptions
import requests
from aiogram import Bot
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters import Text
from aiogram.types import Message, CallbackQuery
from marzban import UserModify

import database as db
import keyboards.user as user_kb
from core.config_parser import FileIDs, marzban_user_prefix
from core.create_bot import dp
from utils import time_funcs, devices as device_utils, pay as pay_utils, vpn, user_vpn as user_vpn_utils
from states.user import UsePromo
from utils.pay import create_pay_week_one_rub


@dp.callback_query_handler(text="use_promo", state="*")
async def use_promo(call: CallbackQuery, state: FSMContext):
    """Описание функции use_promo."""
    await state.finish()
    try:
        await call.message.edit_caption("Введите промокод⤵️", reply_markup=user_kb.back_to_menu)
    except aiogram.utils.exceptions.MessageNotModified:
        pass
    await state.set_state(UsePromo.promo)


@dp.message_handler(state=UsePromo.promo)
async def use_promo_check(message: Message, state: FSMContext, marzban):
    """Описание функции use_promo_check."""
    today_promo = await db.get_param("today_promo")
    limit_promo = await db.get_param("limit_promo")

    promo = await db.get_promo_by_code(message.text.lower())
    if promo is None:
        return await message.answer("⚠️Неверный промокод.")
    if int(today_promo) >= int(limit_promo):
        user = await db.get_user(message.from_user.id)
        if not user["limit_promo_discount"] or user["limit_promo_discount"] + timedelta(days=30) > datetime.now():
            await message.answer("""<b>Лимит активаций промокодов на сегодня уже исчерпан.</b>

Но вы можете использовать уникальную возможность, подключив VPN со скидкой 40%🔥

<b>Предложение действительно 15 минут⤵️</b>""", reply_markup=user_kb.get_buy_vpn_limit_promo_discount())
            await db.update_limit_promo_discount(message.from_user.id)
            await state.finish()
            return
        return await message.answer("⚠️Превышено максимальное количество активаций.")
    user_promo_used = await db.get_user_promo_used(message.from_user.id, promo["promo_id"])
    if user_promo_used is not None:
        return await message.answer("⛔️Данный промокод был использован.")
    await message.answer("☑️Промокод успешно активирован.")

    user_vpn = await db.get_user_vpn(message.from_user.id)
    if not user_vpn:
        await user_vpn_utils.create_user_vpn(
            message.bot, user_id=message.from_user.id, marzban=marzban, days=promo["sub_days"],
            promo_id=promo["promo_id"], is_free=True, tariff='base'
        )
    else:
        if user_vpn["end_time"] > datetime.now():
            end_time = user_vpn["end_time"] + timedelta(days=promo["sub_days"])
        else:
            end_time = datetime.now() + timedelta(days=promo["sub_days"])
        expire = int(end_time.timestamp())
        await db.set_end_time(message.from_user.id, "base", end_time)
        await marzban["api"].modify_user(
            username=marzban_user_prefix + str(message.from_user.id),
            user=UserModify(expire=expire),
            token=await marzban["token"].get_token()
        )
        await message.bot.send_photo(message.from_user.id, photo=FileIDs.logo, caption="Выберите устройство для подключения:",
                             reply_markup=user_kb.get_os(None))

    today_promo = int(today_promo) + 1
    await db.update_param("today_promo", str(today_promo))
    await db.add_user_promo_used(message.from_user.id, promo["promo_id"])
    await state.finish()


@dp.callback_query_handler(Text(startswith="start_week_one_rub:"), state="*")
async def start_week_one_rub(call: CallbackQuery, state: FSMContext):
    """Описание функции start_week_one_rub."""
    mailing_id = int(call.data.split(":")[1])
    if mailing_id == 55 or mailing_id == 54:
        return
    user_promo_mailing = await db.get_user_promo_mailing(call.from_user.id, mailing_id)
    if user_promo_mailing:
        return await call.answer("Вы уже использовали эту акцию!", show_alert=True)
    await create_pay_week_one_rub(call.bot, call.from_user.id, mailing_id)
    await db.add_user_promo_mailing(call.from_user.id, mailing_id)
