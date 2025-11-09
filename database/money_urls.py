"""Модуль money_urls содержит служебные функции приложения."""

from asyncpg import Connection

from database import get_conn


async def add_money_url(money_url_id, amount, limit):
    """Описание функции add_money_url."""
    conn: Connection = await get_conn()
    await conn.execute(
        "INSERT INTO money_urls(money_url_id, amount, use_limit) VALUES ($1, $2, $3) RETURNING *",
        money_url_id, amount, limit)
    await conn.close()


async def get_money_url(money_url_id):
    """Описание функции get_money_url."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        """SELECT mu.money_url_id, amount, use_limit, count(umuu.user_id) as users_count
FROM money_urls mu
         left join user_money_url_used umuu on mu.money_url_id = umuu.money_url_id
WHERE mu.money_url_id = $1
GROUP BY mu.money_url_id, amount, use_limit;""", money_url_id)
    await conn.close()
    return row


async def add_user_money_url_used(user_id, money_url_id):
    """Описание функции add_user_money_url_used."""
    conn: Connection = await get_conn()
    await conn.execute(
        "INSERT INTO user_money_url_used(user_id, money_url_id) VALUES ($1, $2)",
        user_id, money_url_id)
    await conn.close()


async def get_user_money_url_used(user_id, money_url_id):
    """Описание функции get_user_money_url_used."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        """SELECT * FROM user_money_url_used where user_id = $1 and money_url_id = $2""", user_id, money_url_id)
    await conn.close()
    return row


async def get_money_urls_stats():
    """Описание функции get_money_urls_stats."""
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """select mu.money_url_id, amount, use_limit, count(*) as users_count
from money_urls mu
         left join user_money_url_used umuu on mu.money_url_id = umuu.money_url_id
group by mu.money_url_id, amount, use_limit""")
    await conn.close()
    return rows


async def delete_money_url(money_url_id):
    """Описание функции delete_money_url."""
    conn: Connection = await get_conn()
    await conn.execute(
        """DELETE FROM money_urls WHERE money_url_id = $1""", money_url_id)
    await conn.execute("""DELETE FROM user_money_url_used WHERE money_url_id = $1""", money_url_id)
    await conn.close()
