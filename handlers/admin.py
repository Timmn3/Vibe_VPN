"""Модуль `admin` содержит хэндлеры и команды для администраторов бота.

Здесь реализовано:
- выдача/удаление бонусных ссылок (`/freemoney`, `/removefreemoney`);
- управление промокодами (`/addpromo`, `/removepromo`, лимит на промо);
- принудительное изменение срока действия VPN у пользователя (`/expire`);
- выгрузка общей статистики по боту;
- просмотр статистики по серверам, устройствам, рефералкам и промокодам;
- сервисные хэндлеры для получения file_id медиа.
"""

from aiogram.types import CallbackQuery, Message
from marzban import UserModify

import keyboards.admin as admin_kb
from core.config_parser import marzban_user_prefix, BOT_URL, SERVER_URL
from utils import other as other_utils
from datetime import datetime as dt

import httpx
from core.create_bot import dp
import database as db
from utils.servers_stats import get_servers_stats_text
from utils.user_vpn import get_marzban_username


SERVER_STATUS_EMOJI = {
    "connected": "✅",
    "error": "❌",
    "disabled": "🕓",
}


@dp.message_handler(is_admin=True, content_types="photo")
async def photo_id(message: Message):
    """
    Отправляет администратору file_id загруженного фото.

    Удобно для последующего использования фото в боте без повторной загрузки.
    """
    await message.answer(message.photo[-1].file_id)


@dp.message_handler(is_admin=True, content_types="video")
async def video_id(message: Message):
    """
    Отправляет администратору file_id загруженного видео.

    Аналогично фото, нужно для получения file_id.
    """
    await message.answer(message.video.file_id)


@dp.message_handler(is_admin=True, commands="removefreemoney")
async def removefreemoney(message: Message):
    """
    Удаляет бонусную ссылку по её ID.

    Ссылка передаётся как аргумент к команде:
        /removefreemoney <money_url_id>
    """
    money_url_id = message.get_args()
    money_url = await db.get_money_url(money_url_id)
    if money_url is None:
        return await message.answer("Ссылка не найдена")
    await db.delete_money_url(money_url_id)
    await message.answer("Ссылка удалена")


@dp.message_handler(is_admin=True, commands="freemoney")
async def freemoney(message: Message):
    """
    Создаёт бонусную ссылку с разовой раздачей денег.

    Формат:
        /freemoney <amount> <limit>

    где:
      - amount — сколько зачислить;
      - limit — сколько пользователей могут активировать.
    """
    try:
        amount = int(message.get_args().split(" ")[0])
        limit = int(message.get_args().split(" ")[1])
    except (ValueError, IndexError):
        return await message.answer("Команда введена неверно")
    money_url_id = other_utils.get_random_string(15)
    await db.add_money_url(money_url_id, amount, limit)
    await message.answer(f"Ссылка: https://t.me/{BOT_URL}?start={money_url_id}")


@dp.message_handler(is_admin=True, commands="addpromo")
async def add_promo(message: Message):
    """
    Создаёт или переопределяет промокод.

    Формат:
        /addpromo <code> <days>

    Если промокод уже был — он удаляется вместе с использованием пользователями.
    """
    try:
        promo = message.get_args().split(" ")[0].lower()
        days = int(message.get_args().split(" ")[1])
    except (ValueError, IndexError):
        return await message.answer("Команда введена неверно")

    db_promo = await db.get_promo_by_code(promo)
    if db_promo:
        await db.delete_promo_by_code(promo)
        await db.delete_user_promo_used(db_promo["promo_id"])
    await db.add_promo(promo, days)
    await message.answer("Промокод успешно добавлен")


@dp.message_handler(is_admin=True, commands="removepromo")
async def remove_promo(message: Message):
    """
    Удаляет промокод по его коду.

    Формат:
        /removepromo <code>
    """
    try:
        promo = message.get_args().split(" ")[0]
    except (ValueError, IndexError):
        return await message.answer("Команда введена неверно")
    await db.delete_promo_by_code(promo)
    await message.answer("Промокод успешно удалён")


@dp.message_handler(is_admin=True, commands="limitpromo")
async def limit_promo_request(message: Message):
    """
    Обновляет суточный лимит на выдачу промокодов.

    Формат:
        /limitpromo <limit>
    """
    try:
        limit = int(message.get_args())
    except (ValueError, IndexError):
        return await message.answer("Команда введена неверно")
    await db.update_param("limit_promo", str(limit))


@dp.message_handler(is_admin=True, commands="expire")
async def remove_promo(message: Message, marzban):
    """
    Принудительно меняет срок окончания VPN у пользователя и в БД, и в Marzban.

    Формат:
        /expire <user_id> "<dd.mm.YYYY HH:MM>"

    Пример:
        /expire 123456789 25.12.2025 12:00
    """
    try:
        args = message.get_args().split(" ", maxsplit=1)
        user_id = int(args[0])
        end_time = dt.strptime(args[1], "%d.%m.%Y %H:%M")
    except (ValueError, IndexError):
        return await message.answer("Команда введена неверно")
    await db.set_end_time(user_id, "base", end_time)
    expire = int(end_time.timestamp())
    await marzban["api"].modify_user(
        username=marzban_user_prefix + str(user_id),
        user=UserModify(expire=expire),
        token=await marzban["token"].get_token(),
    )
    await message.answer(f"Срок окончания VPN для пользователя {user_id} изменен на {end_time}")


@dp.message_handler(is_admin=True, commands="stats")
async def stats_request(message: Message):
    """
    Отправляет администратору сводную статистику по боту:
    - пользователи
    - заказы (всего, оплаченные, уникальные)
    - бесплатные устройства
    - продления по периодам
    - автопродления
    - Telegram Stars
    """
    users = await db.get_users()
    orders = await db.get_orders()
    paid_orders = await db.get_is_paid_orders(True)
    unique_orders = await db.get_unique_orders()
    free_devices = await db.get_devices_by_is_free(True)
    unfree_devices = await db.get_devices_by_is_free(False)
    free_deleted_devices = await db.get_free_deleted_devices()
    extend_orders = await db.get_period_orders("extend")
    device_orders = await db.get_period_orders("device")
    today_paid_orders = await db.get_today_paid_orders()
    auto_pay = await db.get_count_autopay_devices()
    stars_orders = await db.get_stars_orders()

    await message.answer(
        f"""
Статистика:

- Количество пользователей: {len(users)}
- Заказов всего: {len(orders)}
Оплаченных: {len(paid_orders)}
Уникальных: {len(unique_orders)}
Бесплатных: {len(free_devices) + len(free_deleted_devices)}

Пополнений всего: {len(paid_orders)}
За сегодня: {len(today_paid_orders)}
На сумму: {sum(order['price'] for order in today_paid_orders)}$.

Автопродления:
Подключено: Всего {auto_pay['count_auto']} | Сегодня {auto_pay['count_auto_today']}
Отключено: Всего {auto_pay['count_auto_off']} | Сегодня {auto_pay['count_auto_off_today']}
Использовали скидку 25%: {auto_pay['count_use_discount']}

Продления:
Месяц - {extend_orders['month']}
6 Месяцев - {extend_orders['half_year']}
Год - {extend_orders['year']}
3 Года - {extend_orders['three_years']}

Активно бесплатных: {len(free_devices)}

Активно платных: {len(unfree_devices)}

- За все время:
Месяц - {device_orders['month']}
6 Месяцев - {device_orders['half_year']}
Год - {device_orders['year']}
3 Года - {device_orders['three_years']}

Stars
За сегодня: {stars_orders['daily_fields_amount']} ({stars_orders['daily_amount']}$)
За месяц: {stars_orders['monthly_fields_amount']} ({stars_orders['monthly_amount']}$)
За прошлый месяц: {stars_orders['last_month_fields_amount']} ({stars_orders['last_month_amount']}$)
""",
        reply_markup=admin_kb.admin_menu,
    )


@dp.callback_query_handler(is_admin=True, text="servers_stats")
async def servers_stats(call: CallbackQuery):
    """
    Отправляет администратору текстовую статистику по загруженности серверов.

    Данные берутся из БД и форматируются в удобный вид.
    """
    text = await get_servers_stats_text(brand_name="Green VPN🛡️")
    await call.message.answer(text)
    await call.answer()


@dp.callback_query_handler(is_admin=True, text="devices_stats")
async def devices_stats(call: CallbackQuery):
    """
    Показывает статистику по срокам окончания подписок устройств.

    Строится по данным таблицы `devices`.
    """
    devices = await db.get_devices_stats()
    msg = "Активные ВПН соединения:\n\n"
    for device in devices:
        days = device["days"]
        label = "♾️" if days and days > 1000 else str(days)
        msg += f"Дней: {label} | Польз: {device['count']}\n"
    await call.message.answer(msg)
    await call.answer()


@dp.callback_query_handler(is_admin=True, text="ref_stats")
async def ref_stats(call: CallbackQuery):
    """
    Показывает ТОП по реферальной статистике (первые 50 пользователей):
    - user_id
    - кол-во приглашённых
    - кол-во оплат
    - заработок по партнёрке
    - текущий баланс
    """
    stats = await db.get_ref_stats()
    msg = "Реферальная статистика:\n\n"
    for user in stats[:50]:
        msg += (
            f"{user['user_id']} | {user['users_count']} | {user['pays_count']} | "
            f"{user['profit']} | {user['partner_balance']}\n"
        )
    await call.message.answer(msg, reply_markup=admin_kb.txt_ref_stats)
    await call.answer()


@dp.callback_query_handler(is_admin=True, text="txt_ref_stats")
async def txt_ref_stats(call: CallbackQuery):
    """
    Выгружает полную реферальную статистику в файл и отправляет администратору.
    """
    stats = await db.get_ref_stats()
    msg = "Реферальная статистика:\n\n"
    for user in stats:
        msg += (
            f"{user['user_id']} | {user['users_count']} | {user['pays_count']} | "
            f"{user['profit']} | {user['partner_balance']}\n"
        )
    with open("ref.txt", "w") as f:
        f.write(msg)
    await call.message.answer_document(open("ref.txt", "rb"))
    await call.answer()


@dp.callback_query_handler(is_admin=True, text="promo_stats")
async def promo_stats(call: CallbackQuery):
    """
    Показывает статистику по промокодам:
    - код
    - кол-во дней
    - сколько пользователей активировали
    - сколько промо осталось на сегодня
    """
    stats = await db.get_promo_stats()
    msg = "Промокоды:\n\n"
    for promo in stats:
        msg += f"{promo['sub_days']} <code>{promo['code']}</code> - {promo['users_count']}\n"
    limit_promo = await db.get_param("limit_promo")
    today_promo = await db.get_param("today_promo")
    msg += f"\nЛимит для промокодов - {limit_promo}\nОсталось на сегодня - {int(limit_promo) - int(today_promo)}"
    await call.message.answer(msg)
    await call.answer()


@dp.callback_query_handler(is_admin=True, text="urls_stats")
async def urls_stats(call: CallbackQuery):
    """
    Показывает статистику по бонусным ссылкам (free money):
    - саму ссылку
    - сумму
    - сколько уже использовали / лимит.
    """
    stats = await db.get_money_urls_stats()
    msg = "Бонус ссылки:\n\n"
    for i, money_url in enumerate(stats):
        msg += (
            f"{i + 1}. https://t.me/dubvpnbot?start={money_url['money_url_id']} "
            f"{money_url['amount']} - {money_url['users_count']}/{money_url['use_limit']}\n"
        )
    await call.message.answer(msg, disable_web_page_preview=True)
    await call.answer()


@dp.message_handler(is_admin=True, commands="deluser")
async def delete_user_command(message: Message, marzban):
    """
    Удаляет пользователя (Marzban + БД) по Telegram ID.
    Поведение Marzban: даже при 500 на DELETE делаем контрольный GET — если 404, считаем, что удалён.
    Использование: /deluser 123456789
    """
    args_raw = message.get_args().strip()
    if not args_raw or not args_raw.isdigit():
        return await message.answer("❌ Использование: /deluser <telegram_id>")

    user_id = int(args_raw)

    # 0) Проверяем, что такой юзер есть в нашей БД
    user = await db.get_user(user_id)
    if not user:
        return await message.answer("❗Пользователь не найден в базе данных.")

    # 1) Удаляем профили в Marzban по всем тарифам (если есть)
    user_vpns = await db.get_user_vpns(user_id)  # SELECT * FROM user_vpn WHERE user_id = $1
    mz_deleted = []
    mz_warnings = []

    if user_vpns:
        token = await marzban["token"].get_token()

        async with httpx.AsyncClient(verify=False, timeout=15) as client:
            for uv in user_vpns:
                tariff = uv["tariff"]
                username = get_marzban_username(user_id, tariff)
                url = f"https://{SERVER_URL}/api/user/{username}"

                try:
                    # Пытаемся удалить
                    resp = await client.delete(url, headers={"Authorization": f"Bearer {token}"})

                    if resp.status_code in (200, 204, 404):
                        # 200/204 — удалён; 404 — и так не было. Считаем ок.
                        mz_deleted.append(username)
                        continue

                    # Если 500 или иной код — делаем контрольный GET
                    check = await client.get(url, headers={"Authorization": f"Bearer {token}"})
                    if check.status_code == 404:
                        # Пользователя уже нет — считаем удалённым, не пугаем админа
                        mz_deleted.append(username)
                    else:
                        # Всё ещё существует или непонятный ответ — предупредим
                        mz_warnings.append(f"{tariff}: HTTP {resp.status_code} → GET {check.status_code}")

                except httpx.HTTPError as e:
                    # Сеть/SSL/таймаут — сообщим, но продолжим обработку остальных тарифов
                    mz_warnings.append(f"{tariff}: {e!r}")

    # 2) Чистим БД каскадно
    await db.delete_user_full(user_id)

    # 3) Отчёт администратору
    parts = [f"✅ Пользователь <code>{user_id}</code> и все связанные данные в БД удалены."]
    await message.answer("\n".join(parts))
