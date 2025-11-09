from asyncpg import Connection

from database import get_conn


async def add_device(
    user_id: int,
    end_time,
    promo_id: int | None = None,
    is_free: bool = False,
    yookassa_payment_method: str | None = None,
    server_id: int | None = None,
):
    """
    Создаёт запись об устройстве.
    Важно: server_id нужен, чтобы корректно считалась загрузка серверов.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "INSERT INTO devices(user_id, server_id, end_time, promo_id, is_free, yookassa_payment_method) "
        "VALUES ($1, $2, $3, $4, $5, $6) RETURNING *",
        user_id, server_id, end_time, promo_id, is_free, yookassa_payment_method
    )
    await conn.close()
    return row

async def add_deleted_device(device_id, user_id, server_id, start_time, end_time, has_auto_renewal, is_free, promo_id):
    conn: Connection = await get_conn()
    await conn.execute(
        "INSERT INTO deleted_devices("
        "device_id, user_id, server_id, start_time, end_time, has_auto_renewal, is_free, promo_id) "
        "VALUES ($1, $2, $3, $4, $5, $6, $7, $8)",
        device_id, user_id, server_id, start_time, end_time, has_auto_renewal, is_free, promo_id)
    await conn.close()


async def get_device(device_id):
    conn: Connection = await get_conn()
    row = await conn.fetchrow("""SELECT *, c.country_name as country_name
from devices
left join servers s on devices.server_id = s.server_id
left join countries c on s.country_id = c.country_id 
WHERE device_id = $1""", device_id)
    await conn.close()
    return row


async def get_devices_by_user_id(user_id):
    conn: Connection = await get_conn()
    rows = await conn.fetch("""
SELECT *, c.country_name as country_name
from devices
left join servers s on devices.server_id = s.server_id
left join countries c on s.country_id = c.country_id
WHERE user_id = $1
""", user_id)
    await conn.close()
    return rows


async def get_devices_by_is_free(status):
    conn: Connection = await get_conn()
    rows = await conn.fetch("""
SELECT *
from user_vpn
WHERE is_free = $1 and end_time > now()
""", status)
    await conn.close()
    return rows


async def get_free_deleted_devices():
    conn: Connection = await get_conn()
    rows = await conn.fetch("""
            SELECT *
            FROM deleted_devices
            WHERE is_free
        """)
    await conn.close()
    return rows


async def get_devices_expired_sub_time():
    conn: Connection = await get_conn()
    rows = await conn.fetch("""select * from devices 
left join servers s on devices.server_id = s.server_id
left join countries c on s.country_id = c.country_id where end_time < now()
and yookassa_payment_method is null""")
    await conn.close()
    return rows


async def delete_device(device_id):
    conn: Connection = await get_conn()
    await conn.execute("""DELETE FROM devices WHERE device_id = $1""", device_id)
    await conn.close()


async def get_devices_stats():
    conn: Connection = await get_conn()
    rows = await conn.fetch("""
select date(devices.end_time) - current_date + 1 as days, count(date(devices.end_time) - current_date)
from devices
group by days order by days;
""")
    return rows
