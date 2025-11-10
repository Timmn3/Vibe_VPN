"""Модуль `params` содержит функции для работы с параметрами конфигурации приложения.

Используется для чтения и обновления значений в таблице `config`.
"""

from asyncpg import Connection
from database import get_conn


async def update_param(key: str, value: str | int | float | bool):
    """
    Обновляет значение параметра в таблице `config` по заданному ключу.

    Если параметр существует, его значение заменяется на новое.

    :param key: Ключ параметра (уникальное имя настройки).
    :param value: Новое значение параметра.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE config SET param_value = $2 WHERE param_key = $1",
        key, value
    )
    await conn.close()


async def get_param(key: str):
    """
    Возвращает значение параметра из таблицы `config` по его ключу.

    :param key: Ключ параметра.
    :return: Значение параметра (тип зависит от хранимых данных).
    :raises KeyError: Если параметр с таким ключом не найден.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "SELECT param_value FROM config WHERE param_key = $1",
        key
    )
    await conn.close()
    if not row:
        raise KeyError(f"Parameter '{key}' not found in config table.")
    return row["param_value"]
