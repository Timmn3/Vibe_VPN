from asyncpg import Connection

from database import get_conn


async def add_promo(code, sub_days):
    conn: Connection = await get_conn()
    await conn.execute(
        "INSERT INTO promo(code, sub_days) "
        "VALUES ($1, $2) RETURNING *",
        code, sub_days)
    await conn.close()


async def add_user_promo_used(user_id, promo_id):
    conn: Connection = await get_conn()
    await conn.execute(
        "INSERT INTO user_promo_used(user_id, promo_id) "
        "VALUES ($1, $2) RETURNING *",
        user_id, promo_id)
    await conn.close()


async def delete_promo_by_code(code):
    conn: Connection = await get_conn()
    await conn.execute(
        "DELETE FROM promo WHERE code = $1",
        code)
    await conn.close()


async def delete_user_promo_used(promo_id):
    conn = await get_conn()
    await conn.execute("DELETE FROM user_promo_used WHERE promo_id = $1", promo_id)
    await conn.close()


async def get_promo(promo_id):
    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * from promo WHERE promo_id= $1", promo_id)
    await conn.close()
    return row


async def get_promo_by_code(code):
    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * from promo WHERE code = $1", code)
    await conn.close()
    return row


async def get_user_promo_used(user_id, promo_id):
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "SELECT * from user_promo_used WHERE user_id = $1 and promo_id = $2", user_id, promo_id)
    await conn.close()
    return row


async def get_promo_stats():
    conn: Connection = await get_conn()
    rows = await conn.fetch("""select code, sub_days, count(upu.user_id) as users_count
from promo
         left join user_promo_used upu on promo.promo_id = upu.promo_id
group by code, sub_days order by sub_days""", )
    await conn.close()
    return rows
