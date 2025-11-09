"""Модуль user_vpn содержит служебные функции приложения."""

from asyncpg import Connection

from database import get_conn


async def get_user_vpn(user_id):
    """Описание функции get_user_vpn."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * from user_vpn WHERE user_id = $1 ORDER BY tariff", user_id)
    await conn.close()
    return row


async def get_user_vpns(user_id):
    """Описание функции get_user_vpns."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("SELECT * from user_vpn WHERE user_id = $1 ORDER BY tariff", user_id)
    await conn.close()
    return rows


async def get_user_vpn_by_tariff(user_id, tariff):
    """Описание функции get_user_vpn_by_tariff."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * from user_vpn WHERE user_id = $1 and tariff = $2", user_id, tariff)
    await conn.close()
    return row


async def add_user_vpn(user_id, end_time, promo_id=None, is_free=False, yookassa_payment_method=None, tariff=None):
    """Описание функции add_user_vpn."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "INSERT INTO user_vpn(user_id, end_time, promo_id, is_free, yookassa_payment_method, tariff) "
        "VALUES ($1, $2, $3, $4, $5, $6) RETURNING *",
        user_id, end_time, promo_id, is_free, yookassa_payment_method, tariff)
    await conn.close()
    return row


async def set_subscription_url(user_id, tariff, subscription_url):
    """Описание функции set_subscription_url."""
    conn: Connection = await get_conn()
    await conn.execute("""UPDATE user_vpn SET subscription_url = $2 WHERE user_id = $1 and tariff = $3""", user_id,
                       subscription_url, tariff)
    await conn.close()


async def set_cancel_autopay_date(user_id):
    """Описание функции set_cancel_autopay_date."""
    conn: Connection = await get_conn()
    await conn.execute("""UPDATE user_vpn SET cancel_autopay_date = now() WHERE user_id = $1""", user_id)
    await conn.close()


async def set_yokassa_payment_method(user_id, yookassa_payment_method, tariff=None):
    """Описание функции set_yokassa_payment_method."""
    conn: Connection = await get_conn()
    query = """UPDATE user_vpn SET yookassa_payment_method = $2 WHERE user_id = $1"""
    if tariff:
        query += " and tariff = $3"
        await conn.execute(query, user_id, yookassa_payment_method, tariff)
    else:
        await conn.execute(query, user_id, yookassa_payment_method)
    await conn.close()


async def set_to_extend_discount(user_id, tariff, to_extend_discount):
    """Описание функции set_to_extend_discount."""
    conn: Connection = await get_conn()
    await conn.execute("""UPDATE user_vpn SET to_extend_discount = $2 WHERE user_id = $1 and tariff = $3""", user_id,
                       to_extend_discount, tariff)
    await conn.close()


async def set_extend_discount_is_used(user_id):
    """Описание функции set_extend_discount_is_used."""
    conn: Connection = await get_conn()
    await conn.execute("UPDATE users SET extend_discount_is_used = TRUE WHERE user_id = $1", user_id)
    await conn.close()


async def set_end_time(user_id, tariff, end_time):
    """Описание функции set_end_time."""
    conn: Connection = await get_conn()
    await conn.execute("""UPDATE user_vpn SET end_time = $1, is_notified = False WHERE user_id = $2 and tariff = $3""",
                       end_time,
                       user_id, tariff)
    await conn.close()


async def set_is_free(user_id, tariff, status):
    """Описание функции set_is_free."""
    conn: Connection = await get_conn()
    await conn.execute("""UPDATE user_vpn SET is_free = $1 WHERE user_id = $2 and tariff = $3""", status, user_id,
                       tariff)
    await conn.close()


async def set_user_vpn_status(user_id, tariff, status):
    """Описание функции set_user_vpn_status."""
    conn: Connection = await get_conn()
    await conn.execute("""UPDATE user_vpn SET status = $1 WHERE user_id = $2 and tariff = $3""", status, user_id,
                       tariff)
    await conn.close()


async def get_user_vpn_expired_sub_time_autopay():
    """Описание функции get_user_vpn_expired_sub_time_autopay."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("""select * from user_vpn
where end_time < now() + interval '10 hours'
and yookassa_payment_method is not null and status = 'enabled'""")
    await conn.close()
    return rows


async def add_autopay_attempt(user_id, tariff):
    """Описание функции add_autopay_attempt."""
    conn: Connection = await get_conn()
    await conn.execute(
        """UPDATE user_vpn SET autopay_attempts = autopay_attempts + 1, last_autopay_try = now() WHERE user_id = $1 and tariff = $2""",
        user_id, tariff)
    await conn.close()


async def get_user_vpn_one_day_expired_sub_time():
    """Описание функции get_user_vpn_one_day_expired_sub_time."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("""select * from user_vpn 
where end_time between (now() + interval '1 day' - interval '1 hour') and (now() + interval '1 day') and is_notified = FALSE""")
    return rows


async def set_is_notified(user_id, tariff):
    """Описание функции set_is_notified."""
    conn: Connection = await get_conn()
    await conn.execute("""UPDATE user_vpn SET is_notified = True WHERE user_id = $1 and tariff = $2""", user_id, tariff)
    await conn.close()


async def get_user_vpn_expired_sub_time():
    """Описание функции get_user_vpn_expired_sub_time."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("""select * from user_vpn
where end_time < now()
and yookassa_payment_method is null and status = 'enabled'""")
    await conn.close()
    return rows


async def get_user_vpn_no_expired_sub_time():
    """Описание функции get_user_vpn_no_expired_sub_time."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("""select * from user_vpn where end_time > now() and subscription_url is not null""")
    await conn.close()
    return rows


async def get_user_vpn_with_null_sub_url():
    """Описание функции get_user_vpn_with_null_sub_url."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("""select * from user_vpn where subscription_url is null""")
    await conn.close()
    return rows


# === BALANCER HELPERS ===

async def set_inbound_tag(user_id: int, tariff: str, tag: str):
    """Описание функции set_inbound_tag."""
    conn: Connection = await get_conn()
    await conn.execute(
        """UPDATE user_vpn SET inbound_tag = $3 WHERE user_id = $1 AND tariff = $2""",
        user_id, tariff, tag
    )
    await conn.close()


async def get_active_counts_by_inbound_tag() -> dict[str, int]:
    """
    Возвращает словарь {inbound_tag: count_active},
    где активные = end_time > NOW().
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """SELECT inbound_tag, COUNT(*)::int AS cnt
           FROM user_vpn
           WHERE end_time > NOW()
           GROUP BY inbound_tag"""
    )
    await conn.close()
    return {r["inbound_tag"]: r["cnt"] for r in rows if r["inbound_tag"]}
