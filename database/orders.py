"""Модуль `orders` содержит функции для работы с заказами и связанными метриками."""

import json

from asyncpg import Connection
from database import get_conn


async def add_order(user_id, order_type, price, days=None, tariff: str = "base"):
    """
    Создаёт новый заказ пользователя.

    :param user_id: Идентификатор пользователя.
    :param order_type: Тип заказа (например, 'vpn', 'extend', 'stars').
    :param price: Сумма заказа.
    :param days: Количество дней подписки, если заказ связан с продлением.
    :param tariff: Тариф, к которому относится заказ (по умолчанию 'base').
    :return: Строка (`Record`) с созданным заказом.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "INSERT INTO orders(user_id, order_type, price, days, tariff) "
        "VALUES ($1, $2, $3, $4, $5) RETURNING *",
        user_id, order_type, price, days, tariff
    )
    await conn.close()
    return row


async def get_orders():
    """
    Возвращает все заказы из таблицы `orders`.

    :return: Список записей (`Record`).
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch("SELECT * FROM orders")
    await conn.close()
    return rows


async def get_is_paid_orders(status: bool):
    """
    Возвращает заказы по признаку оплаты.

    :param status: True — только оплаченные, False — только неоплаченные.
    :return: Список записей (`Record`).
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch("SELECT * FROM orders WHERE is_paid = $1", status)
    await conn.close()
    return rows


async def get_count_autopay_devices():
    """
    Возвращает сводную статистику по устройствам с автоплатёжами.

    Статистика берётся из таблицы `devices`:
      - count_auto — всего устройств с указанным `yookassa_payment_method`
      - count_auto_today — создано сегодня с автоплатежом
      - count_auto_off — всего отключённых автоплатежей
      - count_auto_off_today — отключено сегодня
      - count_use_discount — устройств, у которых запланирована скидка на продление

    :return: Одна запись (`Record`) со счётчиками.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        """
        SELECT 
            COUNT(*) FILTER (WHERE yookassa_payment_method IS NOT NULL) AS count_auto,
            COUNT(*) FILTER (WHERE yookassa_payment_method IS NOT NULL AND DATE(start_time) = CURRENT_DATE) AS count_auto_today,
            COUNT(*) FILTER (WHERE cancel_autopay_date IS NOT NULL) AS count_auto_off,
            COUNT(*) FILTER (WHERE cancel_autopay_date IS NOT NULL AND DATE(cancel_autopay_date) = CURRENT_DATE) AS count_auto_off_today,
            COUNT(*) FILTER (WHERE to_extend_discount IS NOT NULL) AS count_use_discount
        FROM devices
        """
    )
    await conn.close()
    return row


async def get_today_paid_orders():
    """
    Возвращает заказы, оплаченные сегодня.

    :return: Список записей (`Record`) из `orders`.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        "SELECT * FROM orders WHERE is_paid = TRUE AND DATE(pay_time) = CURRENT_DATE"
    )
    await conn.close()
    return rows


async def get_unique_orders():
    """
    Возвращает список уникальных пользователей, у которых есть заказы.

    :return: Список записей (`Record`) с полем `user_id`.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch("SELECT DISTINCT user_id FROM orders")
    await conn.close()
    return rows


async def get_period_orders(order_type: str):
    """
    Возвращает статистику по заказам одного типа с разной длительностью.

    Считает количество заказов по полю `days`:
      - 30   дней  → month
      - 182  дня   → half_year
      - 365  дней  → year
      - 1095 дней  → three_years

    :param order_type: Тип заказов, по которому строится статистика.
    :return: Одна запись (`Record`) с агрегированными полями.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        """
        SELECT
            COUNT(*) FILTER (WHERE days = 30)   AS month,
            COUNT(*) FILTER (WHERE days = 182)  AS half_year,
            COUNT(*) FILTER (WHERE days = 365)  AS year,
            COUNT(*) FILTER (WHERE days = 1095) AS three_years
        FROM orders
        WHERE order_type = $1
        """,
        order_type
    )
    await conn.close()
    return row


async def get_order(order_id: int):
    """
    Возвращает заказ по идентификатору.

    :param order_id: Идентификатор заказа.
    :return: Запись (`Record`) из таблицы `orders` или None.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * FROM orders WHERE order_id = $1", order_id)
    await conn.close()
    return row


async def set_is_paid(order_id: int, status: bool, payment_system: str):
    """
    Помечает заказ как оплаченный/неоплаченный и сохраняет платёжную систему.

    Поле `pay_time` устанавливается в текущее время.

    :param order_id: Идентификатор заказа.
    :param status: Признак оплаты.
    :param payment_system: Название платёжной системы (например, 'yookassa', 'stars').
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE orders "
        "SET is_paid = $2, pay_time = NOW(), payment_system = $3 "
        "WHERE order_id = $1",
        order_id, status, payment_system
    )
    await conn.close()


async def set_order_fields(order_id: int, fields: dict):
    """
    Сохраняет дополнительные поля заказа в JSON-формате.

    Используется для хранения служебных данных платёжных систем
    (invoice_id, amount, currency, tg_payment_payload и т.п.).

    :param order_id: Идентификатор заказа.
    :param fields: Словарь с произвольными полями.
    """
    str_fields = json.dumps(fields)
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE orders SET fields = $2 WHERE order_id = $1",
        order_id, str_fields
    )
    await conn.close()


async def get_stars_orders():
    """
    Возвращает агрегированную статистику по заказам, оплаченным через систему 'stars'.

    Считаются суммы:
      - за сегодня (по цене и по полю `fields->>'amount'`);
      - за текущий месяц;
      - за прошлый месяц.

    :return: Одна запись (`Record`) с полями:
             daily_amount,
             daily_fields_amount,
             monthly_amount,
             monthly_fields_amount,
             last_month_amount,
             last_month_fields_amount.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        """
        SELECT
            SUM(price) FILTER (WHERE pay_time::date = CURRENT_DATE) AS daily_amount,
            SUM((fields->>'amount')::numeric) FILTER (WHERE pay_time::date = CURRENT_DATE) AS daily_fields_amount,
            SUM(price) FILTER (WHERE date_trunc('month', pay_time) = date_trunc('month', CURRENT_DATE)) AS monthly_amount,
            SUM((fields->>'amount')::numeric) FILTER (WHERE date_trunc('month', pay_time) = date_trunc('month', CURRENT_DATE)) AS monthly_fields_amount,
            SUM(price) FILTER (WHERE date_trunc('month', pay_time) = date_trunc('month', CURRENT_DATE) - INTERVAL '1 month') AS last_month_amount,
            SUM((fields->>'amount')::numeric) FILTER (WHERE date_trunc('month', pay_time) = date_trunc('month', CURRENT_DATE) - INTERVAL '1 month') AS last_month_fields_amount
        FROM orders
        WHERE is_paid = TRUE AND payment_system = 'stars';
        """
    )
    await conn.close()
    return row
