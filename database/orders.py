"""Модуль orders содержит служебные функции приложения."""

import json

from asyncpg import Connection

from database import get_conn


async def add_order(user_id, order_type, price, days=None, tariff="base"):
    """Описание функции add_order."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "INSERT INTO orders(user_id, order_type, price, days, tariff) "
        "VALUES ($1, $2, $3, $4, $5) RETURNING *",
        user_id, order_type, price, days, tariff)
    await conn.close()
    return row


async def get_orders():
    """Описание функции get_orders."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("SELECT * from orders")
    await conn.close()
    return rows


async def get_is_paid_orders(status):
    """Описание функции get_is_paid_orders."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("SELECT * from orders WHERE is_paid = $1", status)
    await conn.close()
    return rows


async def get_count_autopay_devices():
    """Описание функции get_count_autopay_devices."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow("""SELECT 
    COUNT(*) FILTER (WHERE yookassa_payment_method is not null) AS count_auto,
    COUNT(*) FILTER (WHERE yookassa_payment_method is not null AND DATE(start_time) = CURRENT_DATE) AS count_auto_today,
    COUNT(*) FILTER (WHERE cancel_autopay_date is not null) AS count_auto_off,
    COUNT(*) FILTER (WHERE cancel_autopay_date is not null AND DATE(cancel_autopay_date) = CURRENT_DATE) AS count_auto_off_today,
    COUNT(*) FILTER (WHERE to_extend_discount is not null) AS count_use_discount
FROM devices""")
    await conn.close()
    return row


async def get_today_paid_orders():
    """Описание функции get_today_paid_orders."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("SELECT * from orders WHERE is_paid = True and DATE(pay_time) = current_date")
    await conn.close()
    return rows


async def get_unique_orders():
    """Описание функции get_unique_orders."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("SELECT distinct user_id from orders")
    await conn.close()
    return rows


async def get_period_orders(order_type):
    """Описание функции get_period_orders."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow("""select count(*) FILTER ( WHERE days = 30)   as month,
       count(*) FILTER ( WHERE days = 182)  as half_year,
       count(*) FILTER ( WHERE days = 365)  as year,
       count(*) FILTER ( WHERE days = 1095) as three_years
from orders
where order_type = $1""", order_type)
    await conn.close()
    return row


async def get_order(order_id):
    """Описание функции get_order."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * from orders WHERE order_id = $1", order_id)
    await conn.close()
    return row


async def set_is_paid(order_id, status, payment_system):
    """Описание функции set_is_paid."""
    conn: Connection = await get_conn()
    await conn.execute("UPDATE orders SET is_paid = $2, pay_time = NOW(), payment_system = $3 WHERE order_id = $1",
                       order_id, status, payment_system)
    await conn.close()


async def set_order_fields(order_id, fields):
    """Описание функции set_order_fields."""
    str_fields = json.dumps(fields)
    conn: Connection = await get_conn()
    await conn.execute("UPDATE orders SET fields = $2 WHERE order_id = $1",
                       order_id, str_fields)
    await conn.close()


async def get_stars_orders():
    """Описание функции get_stars_orders."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow("""SELECT
    SUM(price) FILTER (WHERE pay_time::date = CURRENT_DATE) AS daily_amount,
    SUM((fields->>'amount')::numeric) FILTER (WHERE pay_time::date = CURRENT_DATE) AS daily_fields_amount,
    SUM(price) FILTER (WHERE date_trunc('month', pay_time) = date_trunc('month', CURRENT_DATE)) AS monthly_amount,
    SUM((fields->>'amount')::numeric) FILTER (WHERE date_trunc('month', pay_time) = date_trunc('month', CURRENT_DATE)) AS monthly_fields_amount,
    SUM(price) FILTER (WHERE date_trunc('month', pay_time) = date_trunc('month', CURRENT_DATE) - interval '1 month') AS last_month_amount,
    SUM((fields->>'amount')::numeric) FILTER (WHERE date_trunc('month', pay_time) = date_trunc('month', CURRENT_DATE) - interval '1 month') AS last_month_fields_amount
FROM
    orders
where is_paid = true and payment_system = 'stars'
;
""")
    await conn.close()
    return row
