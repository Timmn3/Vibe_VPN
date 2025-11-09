"""Сброс дневного лимита промокодов в базе данных."""

import asyncio

import asyncpg

from core.config_parser import DB


async def main():
    """Подключиться к базе PostgreSQL и обнулить значение лимита на сегодня."""
    conn = await asyncpg.connect(user=DB.user, password=DB.password, database=DB.database, host=DB.host)
    await conn.execute("UPDATE config SET param_value = '0' where param_key = 'today_promo'")


if __name__ == '__main__':
    asyncio.run(main())
