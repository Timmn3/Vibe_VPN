"""Функции для управления устройствами пользователей и связанными записями."""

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
    Добавляет новое устройство пользователя в таблицу `devices`.

    Каждое устройство отражает активную подписку VPN пользователя.
    Поле `server_id` используется для распределения нагрузки между серверами.

    :param user_id: Идентификатор пользователя.
    :param end_time: Дата и время окончания действия устройства (подписки).
    :param promo_id: Идентификатор промокода, если применялся.
    :param is_free: Флаг, указывающий, что устройство выдано бесплатно.
    :param yookassa_payment_method: Способ оплаты через YooKassa, если применялся.
    :param server_id: Идентификатор сервера, к которому привязано устройство.
    :return: Строка с добавленной записью (`Record`), включая все поля устройства.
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
    """
    Сохраняет информацию об удалённом устройстве в архивную таблицу `deleted_devices`.

    Используется для последующего анализа и восстановления статистики.

    :param device_id: Идентификатор устройства.
    :param user_id: Идентификатор пользователя.
    :param server_id: Идентификатор сервера.
    :param start_time: Время начала действия устройства.
    :param end_time: Время окончания действия устройства.
    :param has_auto_renewal: Признак наличия автопродления подписки.
    :param is_free: Флаг бесплатного устройства.
    :param promo_id: Идентификатор использованного промокода.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "INSERT INTO deleted_devices("
        "device_id, user_id, server_id, start_time, end_time, has_auto_renewal, is_free, promo_id) "
        "VALUES ($1, $2, $3, $4, $5, $6, $7, $8)",
        device_id, user_id, server_id, start_time, end_time, has_auto_renewal, is_free, promo_id
    )
    await conn.close()


async def get_device(device_id):
    """
    Возвращает подробную информацию об устройстве по его идентификатору.

    Включает сведения о сервере и стране, если они указаны.

    :param device_id: Идентификатор устройства.
    :return: Строка (`Record`) с полной информацией об устройстве.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        """SELECT *, c.country_name AS country_name
        FROM devices
        LEFT JOIN servers s ON devices.server_id = s.server_id
        LEFT JOIN countries c ON s.country_id = c.country_id
        WHERE device_id = $1""",
        device_id
    )
    await conn.close()
    return row


async def get_devices_by_user_id(user_id):
    """
    Возвращает список всех устройств, принадлежащих указанному пользователю.

    :param user_id: Идентификатор пользователя.
    :return: Список записей (`Record`) с данными об устройствах пользователя.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """SELECT *, c.country_name AS country_name
        FROM devices
        LEFT JOIN servers s ON devices.server_id = s.server_id
        LEFT JOIN countries c ON s.country_id = c.country_id
        WHERE user_id = $1""",
        user_id
    )
    await conn.close()
    return rows


async def get_devices_by_is_free(status: bool):
    """
    Возвращает список активных устройств, выданных бесплатно.

    :param status: Логическое значение (True — бесплатные, False — платные).
    :return: Список записей (`Record`) из таблицы `user_vpn`.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """SELECT *
        FROM user_vpn
        WHERE is_free = $1 AND end_time > NOW()""",
        status
    )
    await conn.close()
    return rows


async def get_free_deleted_devices():
    """
    Возвращает список всех удалённых устройств, предоставлявшихся бесплатно.

    :return: Список записей (`Record`) из таблицы `deleted_devices`, где `is_free = TRUE`.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """SELECT *
        FROM deleted_devices
        WHERE is_free"""
    )
    await conn.close()
    return rows


async def get_devices_expired_sub_time():
    """
    Возвращает устройства с истёкшим сроком действия подписки и без автопродления.

    Используется для дальнейшей обработки (например, отключения устройств).

    :return: Список записей (`Record`) с данными устройств.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """SELECT *
        FROM devices
        LEFT JOIN servers s ON devices.server_id = s.server_id
        LEFT JOIN countries c ON s.country_id = c.country_id
        WHERE end_time < NOW()
          AND yookassa_payment_method IS NULL"""
    )
    await conn.close()
    return rows


async def delete_device(device_id: int):
    """
    Удаляет устройство из таблицы `devices`.

    :param device_id: Идентификатор устройства для удаления.
    """
    conn: Connection = await get_conn()
    await conn.execute("DELETE FROM devices WHERE device_id = $1", device_id)
    await conn.close()


async def get_devices_stats():
    """
    Возвращает статистику по количеству устройств в зависимости от оставшихся дней подписки.

    Поле `days` показывает, через сколько дней закончится подписка.
    Используется для аналитики активности пользователей.

    :return: Список записей (`Record`), каждая из которых содержит:
             - `days` — количество дней до окончания подписки;
             - `count` — количество устройств с таким сроком.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """SELECT DATE(devices.end_time) - CURRENT_DATE + 1 AS days,
                  COUNT(DATE(devices.end_time) - CURRENT_DATE) AS count
        FROM devices
        GROUP BY days
        ORDER BY days;"""
    )
    await conn.close()
    return rows
