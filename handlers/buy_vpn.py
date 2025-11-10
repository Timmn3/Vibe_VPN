"""Модуль `buy_vpn` содержит хэндлеры и вспомогательные функции для покупки и продления VPN.

Поддерживает:
- показ меню покупки/подключения;
- выбор периода и тарифа;
- выдачу бесплатной недели (триал) при выполнении условий;
- оплату обычных и корпоративных тарифов;
- возврат назад к выбору.
"""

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


async def buy_vpn_menu(bot: Bot, user_id: int, msg_id: int | None = None, delete: bool = False):
    """
    Показывает пользователю меню покупки/подключения VPN.

    Логика:
      - определяет, доступен ли пользователю триал (по use_trial_count, last_trial_time и лимиту на сегодня);
      - если сообщение новое — отправляет фото с клавиатурой;
      - если передан msg_id — пытается отредактировать/удалить и показать варианты.

    :param bot: Экземпляр бота.
    :param user_id: Telegram ID пользователя.
    :param msg_id: ID сообщения, которое можно отредактировать/удалить.
    :param delete: Если True — сообщение удаляется и отправляется новое.
    """
    user = await db.get_user(user_id)
    today_promo = await db.get_param("today_promo")
    limit_promo = await db.get_param("limit_promo")

    has_trial = (
        user["use_trial_count"] < 1
        and user["last_trial_time"] < time_funcs.get_now(-30)
        and int(today_promo) < int(limit_promo)
    )
    if msg_id is None:
        await bot.send_photo(user_id, FileIDs.logo, reply_markup=user_kb.get_vpn(has_trial=has_trial))
    else:
        try:
            if delete:
                await bot.delete_message(user_id, msg_id)
                await bot.send_photo(
                    user_id,
                    FileIDs.logo,
                    caption="Пожалуйста, выберите один из предложенных вариантов⤵️",
                    reply_markup=user_kb.get_buy_vpn(has_trial=has_trial),
                )
            else:
                await bot.edit_message_caption(user_id, msg_id, reply_markup=user_kb.get_vpn(has_trial=has_trial))
        except aiogram.utils.exceptions.BadRequest:
            pass


@dp.callback_query_handler(text="buy_vpn", state="*")
async def buy_vpn_menu_call(call: CallbackQuery, state: FSMContext):
    """
    Открывает меню покупки VPN по нажатию inline-кнопки «Подключить VPN».

    :param call: CallbackQuery от пользователя.
    :param state: FSM-состояние.
    """
    await state.finish()
    await buy_vpn_menu(call.bot, call.from_user.id, call.message.message_id)


@dp.message_handler(commands="connect", state="*")
async def buy_vpn_menu_msg(message: Message, state: FSMContext):
    """
    Открывает меню покупки VPN по команде /connect.

    :param message: Входящее сообщение от пользователя.
    :param state: FSM-состояние.
    """
    await state.finish()
    await buy_vpn_menu(message.bot, message.from_user.id)


@dp.callback_query_handler(Text(startswith="back_to_buy_vpn:"))
async def back_to_buy_vpn(call: CallbackQuery, state: FSMContext):
    """
    Возврат в меню покупки VPN из разных подменю (пополнение, выбор устройства и т.п.).

    Callback имеет вид: back_to_buy_vpn:<order_type>
    где order_type может быть:
      - balance — тогда показываем клавиатуру пополнения;
      - device — возвращаем в меню покупки VPN.
    """
    order_type = call.data.split(":")[1]
    if order_type == "balance":
        await call.message.delete()
        await call.message.answer_photo(
            FileIDs.logo,
            caption="Выберите сумму⤵️",
            reply_markup=user_kb.top_up,
        )
    elif order_type == "device":
        await buy_vpn_menu(call.bot, call.from_user.id, call.message.message_id, delete=True)


@dp.callback_query_handler(user_kb.buy_vpn_period_data.filter())
async def buy_vpn_period(call: CallbackQuery, state: FSMContext, callback_data: dict, marzban):
    """
    Обрабатывает выбор периода покупки VPN.

    Если выбран 7-дневный вариант и у пользователя доступен триал — создаёт бесплатный VPN.
    В остальных случаях — создаёт заказ и предлагает оплату.

    :param call: CallbackQuery с выбором периода.
    :param state: FSM-состояние.
    :param callback_data: Данные из callback (days, price).
    :param marzban: Контекст подключения к Marzban для создания пользователя/продления.
    """
    days = int(callback_data["days"])
    price = int(callback_data["price"])
    user = await db.get_user(call.from_user.id)
    if days == 7:
        has_trial = user["use_trial_count"] < 1 and user["last_trial_time"] < time_funcs.get_now(-30)
        if has_trial:
            await user_vpn_utils.create_user_vpn(
                call.bot,
                user_id=call.from_user.id,
                marzban=marzban,
                days=days,
                is_free=True,
                tariff="base",
            )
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
    """
    Обрабатывает продление уже существующего VPN.

    - проверяет, что у пользователя вообще есть VPN;
    - создаёт заказ на продление с нужным количеством дней и ценой.

    :param call: CallbackQuery.
    :param state: FSM-состояние.
    :param callback_data: содержит days и price.
    """
    try:
        user_vpn = await db.get_user_vpn(call.from_user.id)
        if user_vpn is None:
            await call.message.edit_caption(
                """Уважаемый пользователь! Выбранный VPN был удален по истечению срока действия.

Для подключения нового, воспользуйтесь кнопками ниже⤵️""",
                reply_markup=user_kb.get_buy_vpn(),
            )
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
    """
    Показывает выбор периода для корпоративных тарифов.

    :param call: CallbackQuery от пользователя/админа.
    """
    await call.message.edit_caption("Выберите период⤵️", reply_markup=user_kb.corporate_tariffs_periods)


@dp.callback_query_handler(user_kb.corporate_tariff_period_data.filter())
async def extend_period_data(call: CallbackQuery, state: FSMContext, callback_data: dict):
    """
    Показывает выбор количества пользователей после выбора периода корпоративного тарифа.

    :param call: CallbackQuery.
    :param callback_data: содержит period.
    """
    period = callback_data["period"]
    await call.message.edit_caption(
        "Выберите количество пользователей⤵️",
        reply_markup=user_kb.get_corporate_tariffs(period),
    )


@dp.callback_query_handler(user_kb.corporate_tariff_type_data.filter())
async def extend_period_data(call: CallbackQuery, state: FSMContext, callback_data: dict):
    """
    Создаёт заказ на покупку корпоративного тарифа с нужным количеством пользователей.

    :param call: CallbackQuery.
    :param callback_data: содержит type (кол-во пользователей), days и price.
    """
    tariff_type = callback_data["type"]
    days = int(callback_data["days"])
    price = int(callback_data["price"])
    await pay_utils.create_pay(
        call.bot,
        call.from_user.id,
        price,
        "device",
        days=days,
        tariff=f"corporate_{tariff_type}",
    )
    await call.message.delete()
