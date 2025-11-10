"""Модуль `account` содержит хэндлеры и вспомогательные функции для работы
с аккаунтом пользователя: показ активных VPN, инструкций, меню, а также
включение/отключение автопродления.
"""

from datetime import datetime, timedelta
from typing import Optional

from aiogram import Bot
from aiogram.dispatcher import FSMContext
from aiogram.types import Message, CallbackQuery
from aiogram.utils.exceptions import BadRequest, MessageCantBeDeleted, MessageToDeleteNotFound

import database as db
import keyboards.user as user_kb
from core.config_parser import FileIDs, corporate_tariffs, SERVER_URL
from core.create_bot import dp
from handlers.buy_vpn import buy_vpn_menu
from utils import time_funcs, user_vpn as user_vpn_utils


def find_user_vpn_by_tariff(user_vpns, tariff):
    """
    Ищет в списке VPN-подписок пользователя ту, которая соответствует нужному тарифу.

    :param user_vpns: Итерация по записям из `user_vpn` для пользователя.
    :param tariff: Название тарифа (строка).
    :return: Найденная запись VPN или None.
    """
    for user_vpn in user_vpns:
        if user_vpn["tariff"] == tariff:
            return user_vpn


def get_text_for_user_vpn(user_vpn):
    """
    Формирует текст для отображения информации по конкретной VPN-подписке.

    Учитывает:
      - базовый или корпоративный тариф;
      - наличие автопродления и цену продления;
      - дату действия;
      - саму ссылку на подписку.

    :param user_vpn: Запись из таблицы `user_vpn`.
    :return: Готовый текст для отправки пользователю.
    """
    tariff = user_vpn["tariff"]
    try:
        tariff_type = tariff.split("_")[1]
    except IndexError:
        tariff_type = None

    auto_renewal_block = ''
    if user_vpn["yookassa_payment_method"]:
        if tariff == "base":
            extend_amount_text = "3" if user_vpn["to_extend_discount"] and user_vpn[
                "to_extend_discount"] > datetime.now() else "4"
        else:
            extend_amount_text = corporate_tariffs["month"]["price"][int(tariff_type)]
        auto_renewal_block += f"""├ Цена продления: <b>{extend_amount_text}$</b>
└ Автопродление: ✅\n"""

    text = ""
    if user_vpn["tariff"] == "base":
        # text +=f"""├ Дата покупки: <b>{time_funcs.datetime_to_date_str(user_vpn['start_time'])}</b> временно убрал
        # ├ VPN активен до: <b>{time_funcs.datetime_to_date_str(user_vpn['end_time'])}</b>
        text += f"""{auto_renewal_block}
<b>Нажмите, чтобы скопировать VPN⤵️</b>
<code>{user_vpn['subscription_url']}</code>\n\n"""
    else:
        text = f"""<b>Корпоративный VPN</b>: рассчитан до {tariff_type} пользователей⤵️
├ Дата покупки: <b>{time_funcs.datetime_to_date_str(user_vpn['start_time'])}</b>
├ VPN активен до: <b>{time_funcs.datetime_to_date_str(user_vpn['end_time'])}</b>
{auto_renewal_block}
Ссылка для подключения VPN до {tariff_type} пользователей:
<code>{user_vpn['subscription_url']}</code>\n\n"""
    return text


async def _safe_delete_message(message: Optional[Message]):
    """
    Безопасно удаляет сообщение, игнорируя ошибки Telegram.

    Используется, когда мы хотим прибрать за собой «загружаю…» или старое меню.

    :param message: Объект сообщения или None.
    """
    if not message:
        return
    try:
        await message.delete()
    except (MessageCantBeDeleted, MessageToDeleteNotFound, BadRequest):
        pass


async def account_menu(
    bot: Bot,
    user_id: int,
    msg_id: int | None = None,
    message_to_delete: Optional[Message] = None,
):
    """
    Показывает пользователю его личный кабинет/аккаунт: активные VPN или предложение купить.

    Логика:
      1. Смотрим все VPN пользователя.
      2. Если VPN нет — отправляем в меню покупки.
      3. Если есть — собираем текст по каждой подписке и показываем.
      4. Показываем клавиатуру: либо «Мой аккаунт», либо «Купить VPN».

    :param bot: Экземпляр бота.
    :param user_id: Telegram ID пользователя.
    :param msg_id: ID сообщения, к которому можно было бы привязаться (сейчас не используется).
    :param message_to_delete: Сообщение, которое желательно удалить после ответа.
    """
    user_vpns = await db.get_user_vpns(user_id)
    if not user_vpns:
        await buy_vpn_menu(bot, user_id, msg_id=msg_id)
        await _safe_delete_message(message_to_delete)
        return
    user = await db.get_user(user_id)

    text = f"""
🆔<code>{user_id}</code>
"""
    # 💰Мой партнерский счёт: {user['partner_balance']}$ временно убрал

    if any(user_vpn["end_time"] > datetime.now() for user_vpn in user_vpns):
        for user_vpn in user_vpns:
            text += get_text_for_user_vpn(user_vpn)
        kb = user_kb.get_account(any(user_vpn["yookassa_payment_method"] for user_vpn in user_vpns))
    else:
        text += "\nВ настоящий момент, нет активного VPN⤵️"
        kb = user_kb.buy_vpn

    await bot.send_message(
        user_id,
        text=text,
        reply_markup=kb,
    )

    await _safe_delete_message(message_to_delete)


@dp.callback_query_handler(user_kb.instruction_data.filter())
async def instruction_after_buy(call: CallbackQuery, state: FSMContext, callback_data: dict):
    """
    Показывает инструкции по подключению VPN под выбранную ОС.

    Если выбран AndroidTV — отдаём отдельный текст.
    В остальных случаях подставляем ссылку подписки пользователя в шаблон.

    :param call: CallbackQuery от пользователя.
    :param state: FSM-состояние.
    :param callback_data: Распарсенные данные из callback (там есть os).
    """
    os_type = callback_data["os"]
    if os_type == "androidtv":
        await call.message.edit_caption(
            caption="""Чтобы подключить VPN, следуйте инструкции⤵️

1️⃣ Установите на смартфон приложение-пульт для управления телевизором (доступно для iOS и Android) и подключите его к телевизору

2️⃣ Установите приложение v2RayTun на телевизоре, скачать его можно в официальном Google Play на вашем телевизоре

3️⃣ Запустите приложение и перейдите а раздел - "Управление"

4️⃣ В открывшемся окне выберете пункт - "Ручной ввод" и вставьте скопированный ключ из Telegram с помощью приложения-пульта на телефоне. Нажмите "OK" для завершения настройки и включите VPN.

Если v2RayTun не работает, попробуйте v2RayNG. Принцип настройки тот же""",
            reply_markup=user_kb.androidtv,
        )
    else:
        app_url = user_vpn_utils.instructions[os_type]["app_url"]
        user_vpn = await db.get_user_vpn(call.from_user.id)
        sub_url = user_vpn["subscription_url"]
        templates = {
            "android": (
                "1️⃣ Скачайте и установите бесплатное приложение "
                "<a href=\"https://play.google.com/store/apps/details?id=com.v2raytun.android\">V2RayTun</a>\n\n"
                "2️⃣ Нажмите на ключ ниже, чтобы скопировать его\n"
                "<code>{vless}</code>\n\n"
                "3️⃣ В приложении нажмите на значок ➕ в правом верхнем углу и выберите "
                "«Импорт из буфера обмена»\n\n"
                "4️⃣ Нажмите на появившийся профиль, затем на кнопку запуска🚀"
            ),
            "ios": (
                "1️⃣ Скачайте и установите бесплатное приложение "
                "<a href=\"https://apps.apple.com/ru/app/v2raytun/id6476628951\">v2RayTun</a>\n\n"
                "2️⃣ Нажмите на ключ ниже, чтобы скопировать его\n"
                "<code>{vless}</code>\n\n"
                "3️⃣ В приложении v2RayTun нажмите на значок ➕ в правом верхнем углу и выберите "
                "«Добавить из буфера»\n\n"
                "4️⃣ Нажмите на кнопку подключения, чтобы пользоваться VPN"
            ),
            "macos": (
                "1️⃣ Скачайте и установите бесплатное приложение "
                "<a href=\"https://apps.apple.com/us/app/v2box-v2ray-client/id6446814690\">V2Box</a>\n\n"
                "2️⃣ Нажмите на ключ ниже, чтобы скопировать его\n"
                "<code>{vless}</code>\n\n"
                "3️⃣ Во вкладке «Configs» нажмите ➕ и выберите "
                "«Import v2ray uri from clipboard»\n\n"
                "4️⃣ Кликните по ключу и во вкладке «Home» нажмите подключение"
            ),
            "windows": (
                "1️⃣ Скачайте и запустите приложение "
                "<a href=\"https://apps.microsoft.com/detail/9n39w0chlgb9?hl=ru-ru&gl=RU\">V4freedom</a> "
                "от имени администратора\n\n"
                "2️⃣ Нажмите на ключ ниже, чтобы скопировать его\n"
                "<code>{vless}</code>\n\n"
                "3️⃣ Вставьте ключ в поле «VPN url», выберите сервер и нажмите подключение🚀"
            ),
            # для Huawei можно дублировать Android или свой текст
            "huawei": (
                "1️⃣ Установите HiddifyNG/V2Ray\n\n"
                "2️⃣ Нажмите на ключ ниже, чтобы скопировать его\n"
                "<code>{vless}</code>\n\n"
                "3️⃣ В приложении нажмите ➕ → импорт из буфера, затем подключитесь🚀"
            ),
        }

        text = templates.get(os_type, "<code>{vless}</code>").format(vless=sub_url)

        await call.message.edit_caption(
            caption=text,
            reply_markup=user_kb.get_app_and_back(app_url),
        )


# @dp.message_handler(commands="account", state="*") временно убрал
@dp.message_handler(commands=["start", "account"], state="*")
@dp.message_handler(text="🚀 VPN", state="*")
async def account_menu_msg(
    message: Message,
    state: FSMContext,
    marzban,
    preparing_message: Optional[Message] = None,
):
    """
    Хэндлер для /start, /account и кнопки «🚀 VPN».

    Делает:
      1. Проверяет, есть ли пользователь в БД. Если нет — создаёт.
      2. Проверяет возможность выдать пробный VPN (по today/limit и истории).
      3. Если выдали пробный — удаляем «прелоадер».
      4. Если нет — показываем обычное меню аккаунта.

    :param message: Входящее сообщение пользователя.
    :param state: FSM-состояние.
    :param marzban: Подключение/клиент к Marzban (передаётся из диспетчера).
    :param preparing_message: Сообщение-заглушка, которое нужно потом удалить.
    """
    user = await db.get_user(message.from_user.id)
    is_new_user = user is None
    if is_new_user:
        inviter_id = None
        user = await db.add_user(
            message.from_user.id,
            message.from_user.username,
            message.from_user.first_name,
            inviter_id,
        )

    await state.finish()

    created_trial_vpn = False
    if is_new_user:
        today_promo = await db.get_param("today_promo")
        limit_promo = await db.get_param("limit_promo")
        has_trial = (
            user["use_trial_count"] < 1
            and user["last_trial_time"] < time_funcs.get_now(-30)
            and int(today_promo) < int(limit_promo)
        )

        if has_trial:
            await user_vpn_utils.create_user_vpn(
                message.bot,
                user_id=message.from_user.id,
                marzban=marzban,
                days=7,
                is_free=True,
                tariff="base",
                message_to_delete=preparing_message,
            )
            await db.update_trial_info(message.from_user.id)
            updated_today_promo = int(today_promo) + 1
            await db.update_param("today_promo", str(updated_today_promo))
            created_trial_vpn = True

    if not created_trial_vpn:
        await account_menu(
            message.bot,
            message.from_user.id,
            message_to_delete=preparing_message,
        )
    else:
        await _safe_delete_message(preparing_message)


@dp.callback_query_handler(text="my_account")
async def account_menu_call(call: CallbackQuery, state: FSMContext):
    """
    Открывает меню аккаунта по нажатию кнопки «🚀 VPN» / «Мой аккаунт» в inline-меню.

    :param call: CallbackQuery от пользователя.
    :param state: FSM-состояние.
    """
    await account_menu(call.bot, call.from_user.id, msg_id=call.message.message_id)
    await call.answer()


@dp.callback_query_handler(text="change_auto_renewal")
async def change_auto_renewal(call: CallbackQuery, state: FSMContext):
    """
    Первый шаг отключения автопродления: показываем пользователю диалог с подтверждением/скидкой.

    Если у пользователя есть хотя бы одна VPN с указанным способом оплаты —
    показываем расширенный текст и клавиатуру с шагом 1.

    :param call: CallbackQuery от пользователя.
    :param state: FSM-состояние.
    """
    user_vpns = await db.get_user_vpns(call.from_user.id)
    if any(user_vpn["yookassa_payment_method"] for user_vpn in user_vpns):
        # if user_vpn["yookassa_payment_method"] is None or user_vpn["to_extend_discount"] is not None:
        #     await call.message.answer("Вы действительно хотите отключить автопродление?",
        #                               reply_markup=user_kb.get_change_auto_renewal())
        # else:
        await call.message.answer(
            """Вы действительно хотите отключить автопродление?
Оставайтесь  с нами и продолжайте пользоваться преимуществами нашего сервиса⤵️

✅Свободный доступ ко всем заблокированным сервисам и сайтам

✅Быстрое и стабильное соединение

✅Полная анонимность и защита данных

✅<b>Поддержка 24/7</b> - мы всегда рядом, если вам нужна помощь
""",
            reply_markup=user_kb.get_change_auto_renewal_step_1(),
        )
        await call.answer()


@dp.callback_query_handler(text="approve_change_auto_renewal")
async def change_auto_renewal(call: CallbackQuery, state: FSMContext):
    """
    Подтверждение отключения автопродления.

    Снимает метод оплаты в БД и обновляет меню.

    :param call: CallbackQuery от пользователя.
    :param state: FSM-состояние.
    """
    user_vpn = await db.get_user_vpn(call.from_user.id)
    if user_vpn["yookassa_payment_method"] is not None:
        await db.set_cancel_autopay_date(call.from_user.id)

    await db.set_yokassa_payment_method(call.from_user.id, None)
    await call.answer("Автопродление отключено", show_alert=True)
    await call.message.delete()
    await account_menu(call.bot, call.from_user.id)


@dp.callback_query_handler(user_kb.cancel_auto_pay.filter())
async def change_auto_renewal(call: CallbackQuery, state: FSMContext, callback_data: dict):
    """
    Обработчик ветки отключения автопродления по шагам (1 → 2).

    step == 1:
        если автоплатежей нет или скидка уже есть — просто отключаем;
        иначе — показываем шаг со скидкой.
    step == 2:
        выдаём скидку на 90 дней и показываем дату.

    :param call: CallbackQuery от пользователя.
    :param state: FSM-состояние.
    :param callback_data: Данные колбэка (содержит step).
    """
    step = int(callback_data["step"])
    user_vpns = await db.get_user_vpns(call.from_user.id)
    if step == 1:
        if all(user_vpn["yookassa_payment_method"] is None for user_vpn in user_vpns) or \
                any(user_vpn["to_extend_discount"] is not None for user_vpn in user_vpns):
            callback_data["delete"] = 1
            await db.set_yokassa_payment_method(call.from_user.id, None)
            await call.answer("Автопродление отключено", show_alert=True)
            await account_menu(call.bot, call.from_user.id)
        else:
            await call.message.edit_text(
                "🎁Оставайся с нами и получи скидку 25% на 3 месяца!",
                reply_markup=user_kb.get_change_auto_renewal_step_2(),
            )
    elif step == 2:
        # if user_vpn["to_extend_discount"]:
        #     return await call.answer("Скидка уже использована", show_alert=True)
        to_extend_discount = datetime.now() + timedelta(days=90)
        await db.set_to_extend_discount(call.from_user.id, "base", to_extend_discount)
        await db.set_extend_discount_is_used(call.from_user.id)
        await call.message.edit_text(
            f"""✅Скидка успешно применена!

🗓До {to_extend_discount.strftime("%d.%m.%Y")} стоимость подписки составит 3$        
"""
        )
