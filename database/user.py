"""Модуль user содержит служебные функции приложения."""

from asyncpg import Connection

from database import get_conn


async def add_user(user_id, username, firstname, inviter_id):
    """Описание функции add_user."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "INSERT INTO users(user_id, username, firstname, inviter_id) VALUES ($1, $2, $3, $4) RETURNING *",
        user_id, username, firstname, inviter_id)
    await conn.close()
    return row


async def get_users():
    """Описание функции get_users."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("SELECT * from users")
    await conn.close()
    return rows


async def get_users_without_block():
    """Описание функции get_users_without_block."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("SELECT user_id from users WHERE is_blocked = false")
    await conn.close()
    return rows


async def get_users_with_vpn():
    """Описание функции get_users_with_vpn."""
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        "SELECT uv.user_id from user_vpn uv left join users u on uv.user_id = u.user_id WHERE u.is_blocked = false and uv.end_time > NOW()")
    await conn.close()
    return rows


async def get_users_without_vpn():
    """Описание функции get_users_without_vpn."""
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """SELECT distinct u.user_id
from users u
left join user_vpn uv on u.user_id = uv.user_id
WHERE u.is_blocked = false
  and (uv.end_time < NOW() or not exists(select user_id from user_vpn where user_id = u.user_id))""")
    await conn.close()
    return rows


async def get_user(user_id):
    """Описание функции get_user."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * from users WHERE user_id = $1", user_id)
    await conn.close()
    return row


async def update_user_balance(user_id, balance_diff):
    """Описание функции update_user_balance."""
    conn: Connection = await get_conn()
    await conn.execute("UPDATE users SET balance = balance + $2 WHERE user_id = $1", user_id, balance_diff)
    await conn.close()


async def update_user_partner_balance(user_id, balance_diff):
    """Описание функции update_user_partner_balance."""
    conn: Connection = await get_conn()
    await conn.execute("UPDATE users SET partner_balance = partner_balance + $2, "
                       "partner_all_balance = partner_all_balance + $2 WHERE user_id = $1", user_id,
                       balance_diff)
    await conn.close()


async def update_trial_info(user_id):
    """Описание функции update_trial_info."""
    conn: Connection = await get_conn()
    await conn.execute("UPDATE users SET use_trial_count = use_trial_count + 1, last_trial_time = NOW() "
                       "WHERE user_id = $1", user_id)
    await conn.close()


async def get_ref_stat(user_id):
    """Описание функции get_ref_stat."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow("""select (select count(*) from users where inviter_id = $1)     as users_count,
       (select count(*)
        from orders
                 join users u on orders.user_id = u.user_id
        where inviter_id = $1
          and is_paid)                                               as orders_count,
       (select coalesce(sum(price), 0)
        from orders
                 join users u on orders.user_id = u.user_id
        where inviter_id = $1
          and is_paid)                                               as all_sum,
       (select partner_balance from users where user_id = $1) as curr_sum""", user_id)
    await conn.close()
    return row


async def get_ref_stats():
    """Описание функции get_ref_stats."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("""SELECT u.user_id,
       COUNT(r.inviter_id)          AS users_count,
       coalesce((SELECT count(o.price)
                 FROM orders o
                 WHERE o.user_id = u.user_id
                   and is_paid), 0) AS pays_count,
       u.partner_all_balance        as profit,
       u.partner_balance
FROM users u
         LEFT JOIN users r ON u.user_id = r.inviter_id
GROUP BY u.user_id
having COUNT(r.inviter_id) > 0
order by profit desc;""", )
    await conn.close()
    return rows


async def get_help_stat(user_id):
    """Описание функции get_help_stat."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow("""SELECT date_part('day', NOW() - reg_time) AS reg_days,
       (select string_agg(code, ',')
        from promo
                 join user_promo_used upu on promo.promo_id = upu.promo_id and upu.user_id = $1) as promo_codes,

       (select concat(DATE(start_time), '/', DATE(end_time), '\n', subscription_url)
        from user_vpn
        where user_id = $1)                                                                      as active_servers

FROM users
WHERE user_id = $1;""", user_id)
    await conn.close()
    return row


async def update_limit_promo_discount(user_id):
    """Описание функции update_limit_promo_discount."""
    conn: Connection = await get_conn()
    await conn.execute("UPDATE users SET limit_promo_discount = NOW() WHERE user_id = $1", user_id)
    await conn.close()


async def set_approve_rules(user_id, status):
    """Описание функции set_approve_rules."""
    conn: Connection = await get_conn()
    await conn.execute("UPDATE users SET approve_rules = $2 WHERE user_id = $1", user_id, status)
    await conn.close()


async def set_is_blocked(user_id, status):
    """Описание функции set_is_blocked."""
    conn: Connection = await get_conn()
    await conn.execute("UPDATE users SET is_blocked = $2 WHERE user_id = $1", user_id, status)
    await conn.close()


async def set_is_blocked_many(user_ids, status):
    """Описание функции set_is_blocked_many."""
    conn: Connection = await get_conn()
    await conn.execute(f"UPDATE users SET is_blocked = $1 WHERE user_id IN ({','.join(user_ids)})", status)
    await conn.close()


async def delete_user_full(user_id: int):
    """Удаляет пользователя и все его связи в БД (без падения, если часть таблиц отсутствует)."""
    conn: Connection = await get_conn()

    async def safe_delete(table: str, where_sql: str, *params):
        # Удаляем только если таблица существует
        """Описание функции safe_delete."""
        exists = await conn.fetchval("SELECT to_regclass($1)::text", f"public.{table}")
        if exists is not None:
            await conn.execute(f"DELETE FROM {table} {where_sql}", *params)

    try:
        # связанные записи
        await safe_delete("user_vpn", "WHERE user_id = $1", user_id)
        await safe_delete("devices", "WHERE user_id = $1", user_id)
        await safe_delete("orders", "WHERE user_id = $1", user_id)
        await safe_delete("user_promo_used", "WHERE user_id = $1", user_id)
        await safe_delete("user_mailing_promo", "WHERE user_id = $1", user_id)
        # сам пользователь
        await safe_delete("users", "WHERE user_id = $1", user_id)
    finally:
        await conn.close()
