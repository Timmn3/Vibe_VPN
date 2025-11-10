"""Модуль `servers` содержит функции для управления серверами и получения статистики их загрузки."""

from asyncpg import Connection
from database import get_conn


async def get_active_countries_for_change(curr_server_id: int):
    """
    Возвращает список активных стран для смены сервера.

    Для каждой страны определяется текущее количество устройств и максимальный лимит подключений.
    Текущий сервер (curr_server_id) и сервер с ID 20 исключаются из выборки.

    :param curr_server_id: Идентификатор текущего сервера пользователя.
    :return: Список записей (`Record`) с полями:
             - country_name — название страны,
             - country_id — идентификатор страны,
             - count — количество устройств,
             - max_devices — лимит устройств на сервере.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """
        SELECT DISTINCT ON (c.country_name)
            c.country_name,
            c.country_id,
            COUNT(d.device_id),
            s.max_devices
        FROM countries c
        JOIN servers s
            ON c.country_id = s.country_id
           AND s.is_active
           AND s.server_id != $1
           AND s.server_id != 20
        LEFT JOIN devices d
            ON s.server_id = d.server_id
        GROUP BY s.server_id, c.country_id, c.country_name
        ORDER BY c.country_name, c.country_id, COUNT(d.device_id)
        """,
        curr_server_id
    )
    await conn.close()
    return rows


async def get_free_server():
    """
    Возвращает первый доступный сервер с наименьшей загрузкой.

    В выборку не попадают серверы с country_id = 16 и 20.
    Сервер считается свободным, если количество устройств меньше `max_devices`.

    :return: Запись (`Record`) с полями:
             - server_id,
             - server_ip,
             - inbound_id,
             - devices_count.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        """
        SELECT
            s.server_id,
            s.server_ip,
            s.inbound_id,
            COUNT(d.device_id) AS devices_count
        FROM servers s
        LEFT JOIN devices d ON s.server_id = d.server_id
        WHERE s.country_id NOT IN (16, 20)
          AND s.is_active
        GROUP BY s.server_id
        HAVING COUNT(d.device_id) < s.max_devices
        ORDER BY devices_count
        LIMIT 1
        """
    )
    await conn.close()
    return row


async def get_free_server_by_country_id(country_id: int):
    """
    Возвращает наименее загруженный активный сервер в указанной стране.

    :param country_id: Идентификатор страны.
    :return: Запись (`Record`) с данными сервера:
             - server_id,
             - server_ip,
             - inbound_id,
             - devices_count.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        """
        SELECT
            s.server_id,
            s.server_ip,
            s.inbound_id,
            COUNT(d.device_id) AS devices_count
        FROM servers s
        LEFT JOIN devices d ON s.server_id = d.server_id
        WHERE s.country_id = $1
          AND s.is_active
        GROUP BY s.server_id
        ORDER BY devices_count
        LIMIT 1
        """,
        country_id
    )
    await conn.close()
    return row


async def get_server(server_id: int):
    """
    Возвращает сервер по его идентификатору.

    :param server_id: Идентификатор сервера.
    :return: Запись (`Record`) из таблицы `servers` или None.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * FROM servers WHERE server_id = $1", server_id)
    await conn.close()
    return row


async def get_server_with_country(server_id: int):
    """
    Возвращает сервер с дополнительной информацией о стране.

    :param server_id: Идентификатор сервера.
    :return: Запись (`Record`) с полями сервера и страны.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        """
        SELECT *
        FROM servers
        JOIN countries c ON servers.country_id = c.country_id
        WHERE server_id = $1
        """,
        server_id
    )
    await conn.close()
    return row


async def get_servers():
    """
    Возвращает список всех серверов из таблицы `servers`.

    :return: Список записей (`Record`).
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch("SELECT * FROM servers")
    await conn.close()
    return rows


async def get_servers_stats():
    """
    Возвращает базовую статистику по всем серверам.

    Включает:
      - количество подключённых устройств,
      - код страны,
      - активность сервера,
      - лимит устройств (`max_devices`).

    :return: Список записей (`Record`) с полями:
             server_id, server_ip, devices_count, country_code, is_active, max_devices.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """
        SELECT
            s.server_id,
            s.server_ip,
            COUNT(d.device_id) AS devices_count,
            c.country_code,
            s.is_active,
            s.max_devices
        FROM servers s
        LEFT JOIN devices d ON s.server_id = d.server_id
        LEFT JOIN countries c ON s.country_id = c.country_id
        GROUP BY s.server_id, c.country_code
        """
    )
    await conn.close()
    return rows


async def set_server_status(server_id: int, status: bool):
    """
    Обновляет статус активности сервера.

    :param server_id: Идентификатор сервера.
    :param status: Новый статус (True — активен, False — отключён).
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE servers SET is_active = $1 WHERE server_id = $2",
        status, server_id
    )
    await conn.close()


async def get_servers_stats_detailed():
    """
    Возвращает детализированную статистику по серверам с учётом стран и нагрузки.

    :return: Список записей (`Record`) с полями:
             - server_id
             - server_ip
             - devices_count (число устройств на сервере)
             - max_devices (лимит устройств)
             - is_active (флаг активности)
             - country_code
             - country_name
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
        GROUP BY
            s.server_id, s.server_ip, s.max_devices, s.is_active,
            c.country_code, c.country_name
        ORDER BY s.server_id ASC
        """
    )
    await conn.close()
    return rows
