"""Работа с рассылками и связанной пользовательской статистикой."""

from asyncpg import Connection

from database import get_conn


async def add_mailing(user_id, mailing_type):
    """Создать запись рассылки с указанием инициатора и типа."""

    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "INSERT INTO mailings (mailing_id, status, creator_id, mailing_type) VALUES (DEFAULT, DEFAULT, $1, $2) RETURNING *",
        user_id, mailing_type
    )
    await conn.close()
    return row


async def get_mailing(mailing_id):
    """Получить рассылку по идентификатору."""

    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * from mailings WHERE mailing_id = $1", mailing_id)
    await conn.close()
    return row


async def get_user_promo_mailing(user_id, mailing_id):
    """Проверить, участвовал ли пользователь в промо-рассылке."""

    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * from user_mailing_promo WHERE mailing_id = $1 AND user_id = $2", mailing_id, user_id)
    await conn.close()
    return row


async def add_user_promo_mailing(user_id, mailing_id):
    """Зафиксировать участие пользователя в промо-рассылке."""

    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "INSERT INTO user_mailing_promo (user_id, mailing_id) VALUES ($1, $2) RETURNING *",
        user_id, mailing_id
    )
    await conn.close()
    return row


async def get_last_mailing():
    """Получить последнюю созданную рассылку."""

    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "SELECT * FROM mailings WHERE mailing_id = (SELECT MAX(mailing_id) FROM mailings)"
    )
    await conn.close()
    return row
