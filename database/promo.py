"""Модуль `promo` содержит функции для управления промокодами и учёта их использования пользователями."""

from asyncpg import Connection
from database import get_conn


async def add_promo(code: str, sub_days: int):
    """
    Добавляет новый промокод в таблицу `promo`.

    :param code: Текстовое значение промокода.
    :param sub_days: Количество бонусных дней, предоставляемых при активации промокода.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "INSERT INTO promo(code, sub_days) VALUES ($1, $2) RETURNING *",
        code, sub_days
    )
    await conn.close()


async def add_user_promo_used(user_id: int, promo_id: int):
    """
    Добавляет запись о том, что пользователь использовал конкретный промокод.

    :param user_id: Идентификатор пользователя.
    :param promo_id: Идентификатор промокода.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "INSERT INTO user_promo_used(user_id, promo_id) VALUES ($1, $2) RETURNING *",
        user_id, promo_id
    )
    await conn.close()


async def delete_promo_by_code(code: str):
    """
    Удаляет промокод из таблицы `promo` по его коду.

    :param code: Текстовое значение промокода.
    """
    conn: Connection = await get_conn()
    await conn.execute("DELETE FROM promo WHERE code = $1", code)
    await conn.close()


async def delete_user_promo_used(promo_id: int):
    """
    Удаляет все записи об использовании указанного промокода пользователями.

    :param promo_id: Идентификатор промокода.
    """
    conn: Connection = await get_conn()
    await conn.execute("DELETE FROM user_promo_used WHERE promo_id = $1", promo_id)
    await conn.close()


async def get_promo(promo_id: int):
    """
    Возвращает информацию о промокоде по его идентификатору.

    :param promo_id: Идентификатор промокода.
    :return: Запись (`Record`) из таблицы `promo` или None, если не найдено.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * FROM promo WHERE promo_id = $1", promo_id)
    await conn.close()
    return row


async def get_promo_by_code(code: str):
    """
    Возвращает информацию о промокоде по его текстовому значению.

    :param code: Текстовое значение промокода.
    :return: Запись (`Record`) из таблицы `promo` или None, если не найдено.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * FROM promo WHERE code = $1", code)
    await conn.close()
    return row


async def get_user_promo_used(user_id: int, promo_id: int):
    """
    Проверяет, использовал ли пользователь указанный промокод.

    :param user_id: Идентификатор пользователя.
    :param promo_id: Идентификатор промокода.
    :return: Запись (`Record`) из таблицы `user_promo_used` или None.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "SELECT * FROM user_promo_used WHERE user_id = $1 AND promo_id = $2",
        user_id, promo_id
    )
    await conn.close()
    return row


async def get_promo_stats():
    """
    Возвращает статистику использования всех промокодов.

    Для каждого промокода отображаются:
      - `code` — текстовое значение промокода;
      - `sub_days` — количество бонусных дней;
      - `users_count` — сколько пользователей активировали данный промокод.

    :return: Список записей (`Record`) с агрегированной статистикой.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """
        SELECT
            code,
            sub_days,
            COUNT(upu.user_id) AS users_count
        FROM promo
        LEFT JOIN user_promo_used upu ON promo.promo_id = upu.promo_id
        GROUP BY code, sub_days
        ORDER BY sub_days
        """
    )
    await conn.close()
    return rows
