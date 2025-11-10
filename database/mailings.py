"""Функции для управления рассылками и учёта участия пользователей в них."""

from asyncpg import Connection
from database import get_conn


async def add_mailing(user_id: int, mailing_type: str):
    """
    Создаёт новую запись о рассылке.

    Каждая рассылка содержит информацию об инициаторе (создателе)
    и типе рассылки (например, промо, уведомление, системная).

    :param user_id: Идентификатор пользователя, создавшего рассылку.
    :param mailing_type: Тип рассылки (строка, например: 'promo', 'system', 'update').
    :return: Строка (`Record`) с добавленной записью из таблицы `mailings`.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "INSERT INTO mailings (mailing_id, status, creator_id, mailing_type) "
        "VALUES (DEFAULT, DEFAULT, $1, $2) RETURNING *",
        user_id, mailing_type
    )
    await conn.close()
    return row


async def get_mailing(mailing_id: int):
    """
    Возвращает запись рассылки по её идентификатору.

    :param mailing_id: Уникальный идентификатор рассылки.
    :return: Строка (`Record`) с данными рассылки или `None`, если не найдена.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * FROM mailings WHERE mailing_id = $1", mailing_id)
    await conn.close()
    return row


async def get_user_promo_mailing(user_id: int, mailing_id: int):
    """
    Проверяет, участвовал ли указанный пользователь в промо-рассылке.

    Используется для предотвращения повторного начисления бонусов
    или повторного участия в акции.

    :param user_id: Идентификатор пользователя.
    :param mailing_id: Идентификатор рассылки.
    :return: Строка (`Record`) из таблицы `user_mailing_promo` или `None`, если записи нет.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "SELECT * FROM user_mailing_promo WHERE mailing_id = $1 AND user_id = $2",
        mailing_id, user_id
    )
    await conn.close()
    return row


async def add_user_promo_mailing(user_id: int, mailing_id: int):
    """
    Фиксирует участие пользователя в промо-рассылке.

    Добавляет запись в таблицу `user_mailing_promo`.

    :param user_id: Идентификатор пользователя.
    :param mailing_id: Идентификатор промо-рассылки.
    :return: Строка (`Record`) с добавленной записью.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "INSERT INTO user_mailing_promo (user_id, mailing_id) VALUES ($1, $2) RETURNING *",
        user_id, mailing_id
    )
    await conn.close()
    return row


async def get_last_mailing():
    """
    Возвращает последнюю (самую свежую) рассылку из таблицы `mailings`.

    :return: Строка (`Record`) с данными последней рассылки.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "SELECT * FROM mailings WHERE mailing_id = (SELECT MAX(mailing_id) FROM mailings)"
    )
    await conn.close()
    return row
