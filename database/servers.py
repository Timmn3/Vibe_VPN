"""Модуль servers содержит служебные функции приложения."""

from asyncpg import Connection

from database import get_conn


async def get_active_countries_for_change(curr_server_id):
    """Описание функции get_active_countries_for_change."""
    conn: Connection = await get_conn()
    row = await conn.fetch(
        """select distinct on (c.country_name) country_name, c.country_id, count(d.device_id), s.max_devices
from countries c
         join servers s on c.country_id = s.country_id and s.is_active and s.server_id != $1 and s.server_id != 20
         left join devices d on s.server_id = d.server_id
group by s.server_id, c.country_id, c.country_name
order by c.country_name, c.country_id, count(d.device_id)""", curr_server_id)

    await conn.close()
    return row


async def get_free_server():
    """Описание функции get_free_server."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "select servers.server_id, servers.server_ip, servers.inbound_id, count(device_id) as devices_count "
        "from servers left join devices d on servers.server_id = d.server_id "
        "where servers.country_id != 16 and servers.country_id != 20 and is_active group by servers.server_id having count(device_id) < max_devices "
        "order by devices_count limit 1")


    await conn.close()
    return row


async def get_free_server_by_country_id(country_id):
    """Описание функции get_free_server_by_country_id."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "select servers.server_id, servers.server_ip, servers.inbound_id, count(device_id) as devices_count "
        "from servers left join devices d on servers.server_id = d.server_id "
        "where servers.country_id = $1 and is_active group by servers.server_id "
        "order by devices_count limit 1", country_id)

    await conn.close()
    return row


async def get_server(server_id):
    """Описание функции get_server."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * from servers WHERE server_id = $1", server_id)
    await conn.close()
    return row

async def get_server_with_country(server_id):
    """Описание функции get_server_with_country."""
    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * from servers JOIN public.countries c on servers.country_id = c.country_id WHERE server_id = $1", server_id)
    await conn.close()
    return row

async def get_servers():
    """Описание функции get_servers."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("SELECT * from servers")
    await conn.close()
    return rows


async def get_servers_stats():
    """Описание функции get_servers_stats."""
    conn: Connection = await get_conn()
    rows = await conn.fetch("""SELECT servers.server_id, server_ip, count(device_id) as devices_count, country_code, is_active, max_devices
from servers
         left join devices d on servers.server_id = d.server_id
         left join countries c on servers.country_id = c.country_id
group by servers.server_id, country_code;""")
    await conn.close()
    return rows


async def set_server_status(server_id, status):
    """Описание функции set_server_status."""
    conn: Connection = await get_conn()
    await conn.execute("UPDATE servers SET is_active = $1 WHERE green_vpn.public.servers.server_id = $2", status,
                       server_id)
    await conn.close()


async def get_servers_stats_detailed():
    """
    Возвращает строки по серверам с присоединёнными данными страны и загрузкой:
    - server_id
    - server_ip
    - devices_count (сколько пользователей на сервере)
    - max_devices (лимит)
    - is_active
    - country_code (например, 'DE')
    - country_name (например, 'Германия')
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """
        SELECT
            s.server_id,
            s.server_ip,
            COALESCE(COUNT(d.device_id), 0)::int AS devices_count,
            s.max_devices::int,
            s.is_active,
            c.country_code,
            c.country_name
        FROM servers s
        LEFT JOIN devices d ON s.server_id = d.server_id
        LEFT JOIN countries c ON s.country_id = c.country_id
        GROUP BY s.server_id, s.server_ip, s.max_devices, s.is_active, c.country_code, c.country_name
        ORDER BY s.server_id ASC
        """
    )
    await conn.close()
    return rows
