"""Модуль `money_urls` содержит вспомогательные функции для управления
платёжными ссылками и статистикой их использования пользователями.
"""

from asyncpg import Connection
from database import get_conn


async def add_money_url(money_url_id: str, amount: float, limit: int) -> None:
    """
    Добавляет новую платёжную ссылку в таблицу `money_urls`.

    :param money_url_id: Уникальный идентификатор платёжной ссылки.
    :param amount: Сумма, привязанная к данной ссылке.
    :param limit: Максимальное количество использований ссылки.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "INSERT INTO money_urls(money_url_id, amount, use_limit) VALUES ($1, $2, $3) RETURNING *",
        money_url_id, amount, limit
    )
    await conn.close()


async def get_money_url(money_url_id: str):
    """
    Получает информацию о платёжной ссылке по её идентификатору.

    :param money_url_id: Уникальный идентификатор платёжной ссылки.
    :return: Строка с полями `money_url_id`, `amount`, `use_limit` и количеством пользователей,
             использовавших ссылку (`users_count`).
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        """
        SELECT mu.money_url_id, amount, use_limit, COUNT(umuu.user_id) AS users_count
        FROM money_urls mu
                 LEFT JOIN user_money_url_used umuu ON mu.money_url_id = umuu.money_url_id
        WHERE mu.money_url_id = $1
        GROUP BY mu.money_url_id, amount, use_limit;
        """,
        money_url_id,
    )
    await conn.close()
    return row


async def add_user_money_url_used(user_id: int, money_url_id: str) -> None:
    """
    Регистрирует использование пользователем указанной платёжной ссылки.

    :param user_id: Идентификатор пользователя.
    :param money_url_id: Идентификатор платёжной ссылки.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "INSERT INTO user_money_url_used(user_id, money_url_id) VALUES ($1, $2)",
        user_id, money_url_id
    )
    await conn.close()


async def get_user_money_url_used(user_id: int, money_url_id: str):
    """
    Проверяет, использовал ли пользователь данную платёжную ссылку.

    :param user_id: Идентификатор пользователя.
    :param money_url_id: Идентификатор платёжной ссылки.
    :return: Строка записи из таблицы `user_money_url_used` или None, если не найдено.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "SELECT * FROM user_money_url_used WHERE user_id = $1 AND money_url_id = $2",
        user_id, money_url_id
    )
    await conn.close()
    return row


async def get_money_urls_stats():
    """
    Возвращает статистику по всем платёжным ссылкам.

    :return: Список записей, содержащих:
             - `money_url_id` — идентификатор ссылки,
             - `amount` — сумма,
             - `use_limit` — лимит использований,
             - `users_count` — количество пользователей, использовавших ссылку.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """
        SELECT mu.money_url_id, amount, use_limit, COUNT(*) AS users_count
        FROM money_urls mu
                 LEFT JOIN user_money_url_used umuu ON mu.money_url_id = umuu.money_url_id
        GROUP BY mu.money_url_id, amount, use_limit;
        """
    )
    await conn.close()
    return rows


async def delete_money_url(money_url_id: str) -> None:
    """
    Удаляет платёжную ссылку и все связанные с ней записи об использовании.

    :param money_url_id: Уникальный идентификатор платёжной ссылки.
    """
    conn: Connection = await get_conn()
    await conn.execute("DELETE FROM money_urls WHERE money_url_id = $1", money_url_id)
    await conn.execute("DELETE FROM user_money_url_used WHERE money_url_id = $1", money_url_id)
    await conn.close()
