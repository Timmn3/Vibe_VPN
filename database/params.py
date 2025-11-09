from asyncpg import Connection

from database import get_conn


async def update_param(key, value):
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE config SET param_value = $2 WHERE param_key = $1",
        key, value)
    await conn.close()


async def get_param(key):
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "SELECT param_value FROM config WHERE param_key = $1", key)
    await conn.close()
    return row["param_value"]
