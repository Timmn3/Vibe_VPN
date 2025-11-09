"""Модуль buy_vpn содержит служебные функции приложения."""

from datetime import timedelta

import aiogram.utils.exceptions
import requests
from aiogram import Bot
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters import Text
from aiogram.types import CallbackQuery, Message

import database as db
import keyboards.user as user_kb
from core.config_parser import FileIDs, CODER
from core.create_bot import dp
from utils import time_funcs, user_vpn as user_vpn_utils, pay as pay_utils, vpn


async def buy_vpn_menu(bot: Bot, user_id, msg_id=None, delete=False):
    """Описание функции buy_vpn_menu."""
    user = await db.get_user(user_id)
    today_promo = await db.get_param("today_promo")
    limit_promo = await db.get_param("limit_promo")

    has_trial = user["use_trial_count"] < 1 and user["last_trial_time"] < time_funcs.get_now(-30) and int(
        today_promo) < int(limit_promo)
    if msg_id is None:
        await bot.send_photo(user_id, FileIDs.logo, reply_markup=user_kb.get_vpn(has_trial=has_trial))
    else:
        try:
            if delete:
                await bot.delete_message(user_id, msg_id)
                await bot.send_photo(user_id, FileIDs.logo,
                                     caption="Пожалуйста, выберите один из предложенных вариантов⤵️",
                                     reply_markup=user_kb.get_buy_vpn(has_trial=has_trial))
            else:
                await bot.edit_message_caption(user_id, msg_id, reply_markup=user_kb.get_vpn(has_trial=has_trial))
        except aiogram.utils.exceptions.BadRequest:
            pass


@dp.callback_query_handler(text="buy_vpn", state="*")
async def buy_vpn_menu_call(call: CallbackQuery, state: FSMContext):
    """Описание функции buy_vpn_menu_call."""
    await state.finish()
    await buy_vpn_menu(call.bot, call.from_user.id, call.message.message_id)


@dp.message_handler(commands="connect", state="*")
async def buy_vpn_menu_msg(message: Message, state: FSMContext):
    """Описание функции buy_vpn_menu_msg."""
    await state.finish()
    await buy_vpn_menu(message.bot, message.from_user.id)


@dp.callback_query_handler(Text(startswith="back_to_buy_vpn:"))
async def back_to_buy_vpn(call: CallbackQuery, state: FSMContext):
    """Описание функции back_to_buy_vpn."""
    order_type = call.data.split(":")[1]
    if order_type == "balance":
        await call.message.delete()
        await call.message.answer_photo(FileIDs.logo, caption="Выберите сумму⤵️", reply_markup=user_kb.top_up)
    elif order_type == "device":
        await buy_vpn_menu(call.bot, call.from_user.id, call.message.message_id, delete=True)
    # await buy_vpn_menu(call.bot, call.from_user.id, call.message.message_id, delete=True)


@dp.callback_query_handler(user_kb.buy_vpn_period_data.filter())
async def buy_vpn_period(call: CallbackQuery, state: FSMContext, callback_data: dict, marzban):
    """Описание функции buy_vpn_period."""
    days = int(callback_data["days"])
    price = int(callback_data["price"])
    user = await db.get_user(call.from_user.id)
    if days == 7:
        has_trial = user["use_trial_count"] < 1 and user["last_trial_time"] < time_funcs.get_now(-30)
        if has_trial:
            await user_vpn_utils.create_user_vpn(call.bot, user_id=call.from_user.id, marzban=marzban, days=days,
                                                 is_free=True, tariff='base')
            await db.update_trial_info(call.from_user.id)
            today_promo = await db.get_param("today_promo")
            today_promo = int(today_promo) + 1
            await db.update_param("today_promo", str(today_promo))
            return await call.answer()
        else:
            return await call.answer()
    else:
        await pay_utils.create_pay(call.bot, call.from_user.id, price, "device", days=days)
        await call.message.delete()
        return
    await call.answer()


@dp.callback_query_handler(user_kb.extend_period_data.filter())
async def extend_period_data(call: CallbackQuery, state: FSMContext, callback_data: dict):
    """Описание функции extend_period_data."""
    try:
        user_vpn = await db.get_user_vpn(call.from_user.id)
        if user_vpn is None:
            await call.message.edit_caption("""Уважаемый пользователь! Выбранный VPN был удален по истечению срока действия.

Для подключения нового, воспользуйтесь кнопками ниже⤵️""", reply_markup=user_kb.get_buy_vpn())
            return
        days = int(callback_data["days"])
        price = int(callback_data["price"])
        await pay_utils.create_pay(call.bot, call.from_user.id, price, "extend", days=days)
        await call.message.delete()

    except Exception as e:
        await call.answer("Произошла ошибка, попробуйте ещё раз или обратитесь в тех поддержку", show_alert=True)
        await call.bot.send_message(CODER, e)


@dp.callback_query_handler(text="corporate_tariffs", state="*")
async def corporate_tariffs_handler(call: CallbackQuery):
    """Описание функции corporate_tariffs_handler."""
    await call.message.edit_caption("Выберите период⤵️", reply_markup=user_kb.corporate_tariffs_periods)


@dp.callback_query_handler(user_kb.corporate_tariff_period_data.filter())
async def extend_period_data(call: CallbackQuery, state: FSMContext, callback_data: dict):
    """Описание функции extend_period_data."""
    period = callback_data["period"]
    await call.message.edit_caption(
        "Выберите количество пользователей⤵️",
        reply_markup=user_kb.get_corporate_tariffs(period)
    )


@dp.callback_query_handler(user_kb.corporate_tariff_type_data.filter())
async def extend_period_data(call: CallbackQuery, state: FSMContext, callback_data: dict):
    """Описание функции extend_period_data."""
    tariff_type = callback_data["type"]
    days = int(callback_data["days"])
    price = int(callback_data["price"])
    await pay_utils.create_pay(call.bot, call.from_user.id, price, "device", days=days, tariff=f"corporate_{tariff_type}")
    await call.message.delete()
