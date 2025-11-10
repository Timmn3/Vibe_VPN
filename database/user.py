"""Модуль `user` содержит функции для работы с пользователями и их статистикой."""

from asyncpg import Connection

from database import get_conn


async def add_user(user_id: int, username: str | None, firstname: str | None, inviter_id: int | None):
    """
    Добавляет нового пользователя в таблицу `users`.

    :param user_id: Telegram ID пользователя (PK).
    :param username: Никнейм пользователя в Telegram (может быть None).
    :param firstname: Имя пользователя.
    :param inviter_id: ID пользователя, который пригласил (реферал), может быть None.
    :return: Запись (`Record`) с добавленным пользователем.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "INSERT INTO users(user_id, username, firstname, inviter_id) "
        "VALUES ($1, $2, $3, $4) RETURNING *",
        user_id, username, firstname, inviter_id
    )
    await conn.close()
    return row


async def get_users():
    """
    Возвращает всех пользователей.

    :return: Список записей (`Record`) из таблицы `users`.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch("SELECT * FROM users")
    await conn.close()
    return rows


async def get_users_without_block():
    """
    Возвращает ID всех пользователей, которые не заблокированы.

    :return: Список записей (`Record`) с полем `user_id`.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch("SELECT user_id FROM users WHERE is_blocked = FALSE")
    await conn.close()
    return rows


async def get_users_with_vpn():
    """
    Возвращает пользователей, у которых есть активная VPN-подписка и они не заблокированы.

    :return: Список записей (`Record`) с полем `user_id`.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """
        SELECT uv.user_id
        FROM user_vpn uv
        LEFT JOIN users u ON uv.user_id = u.user_id
        WHERE u.is_blocked = FALSE
          AND uv.end_time > NOW()
        """
    )
    await conn.close()
    return rows


async def get_users_without_vpn():
    """
    Возвращает пользователей, у которых нет активной VPN-подписки.

    Условие:
      - пользователь не заблокирован;
      - либо подписка истекла,
      - либо подписок у него нет вовсе.

    :return: Список записей (`Record`) с полем `user_id`.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """
        SELECT DISTINCT u.user_id
        FROM users u
        LEFT JOIN user_vpn uv ON u.user_id = uv.user_id
        WHERE u.is_blocked = FALSE
          AND (uv.end_time < NOW()
               OR NOT EXISTS (SELECT user_id FROM user_vpn WHERE user_id = u.user_id))
        """
    )
    await conn.close()
    return rows


async def get_user(user_id: int):
    """
    Возвращает информацию о пользователе по его ID.

    :param user_id: Telegram ID пользователя.
    :return: Запись (`Record`) из таблицы `users` или None.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow("SELECT * FROM users WHERE user_id = $1", user_id)
    await conn.close()
    return row


async def update_user_balance(user_id: int, balance_diff):
    """
    Изменяет баланс пользователя на указанную величину.

    :param user_id: Telegram ID пользователя.
    :param balance_diff: Сколько добавить (или вычесть, если число отрицательное).
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE users SET balance = balance + $2 WHERE user_id = $1",
        user_id, balance_diff
    )
    await conn.close()


async def update_user_partner_balance(user_id: int, balance_diff):
    """
    Обновляет партнёрский баланс пользователя.

    Одновременно увеличивает:
      - текущий партнёрский баланс (`partner_balance`);
      - общий заработок по партнёрке (`partner_all_balance`).

    :param user_id: Telegram ID пользователя.
    :param balance_diff: Сумма к добавлению.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE users "
        "SET partner_balance = partner_balance + $2, "
        "    partner_all_balance = partner_all_balance + $2 "
        "WHERE user_id = $1",
        user_id, balance_diff
    )
    await conn.close()


async def update_trial_info(user_id: int):
    """
    Обновляет информацию об использованном тестовом периоде.

    Увеличивает счётчик попыток и ставит текущее время последним использованием.

    :param user_id: Telegram ID пользователя.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE users "
        "SET use_trial_count = use_trial_count + 1, "
        "    last_trial_time = NOW() "
        "WHERE user_id = $1",
        user_id
    )
    await conn.close()


async def get_ref_stat(user_id: int):
    """
    Возвращает реферальную статистику по конкретному пользователю.

    В выборку входит:
      - users_count — сколько людей привёл этот пользователь;
      - orders_count — сколько оплат пришло от его рефералов;
      - all_sum — какая сумма оплачена его рефералами;
      - curr_sum — его текущий партнёрский баланс.

    :param user_id: Telegram ID пользователя.
    :return: Запись (`Record`) со статистикой.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        """
        SELECT
            (SELECT COUNT(*) FROM users WHERE inviter_id = $1) AS users_count,
            (SELECT COUNT(*)
             FROM orders
             JOIN users u ON orders.user_id = u.user_id
             WHERE inviter_id = $1 AND is_paid) AS orders_count,
            (SELECT COALESCE(SUM(price), 0)
             FROM orders
             JOIN users u ON orders.user_id = u.user_id
             WHERE inviter_id = $1 AND is_paid) AS all_sum,
            (SELECT partner_balance FROM users WHERE user_id = $1) AS curr_sum
        """,
        user_id
    )
    await conn.close()
    return row


async def get_ref_stats():
    """
    Возвращает общую статистику по всем пользователям, имеющим рефералов.

    :return: Список записей (`Record`) с полями:
             - user_id
             - users_count — сколько рефералов
             - pays_count — сколько оплат у этого пользователя
             - profit — общий партнёрский заработок
             - partner_balance — текущий партнёрский баланс
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """
        SELECT
            u.user_id,
            COUNT(r.inviter_id) AS users_count,
            COALESCE((
                SELECT COUNT(o.price)
                FROM orders o
                WHERE o.user_id = u.user_id
                  AND is_paid
            ), 0) AS pays_count,
            u.partner_all_balance AS profit,
            u.partner_balance
        FROM users u
        LEFT JOIN users r ON u.user_id = r.inviter_id
        GROUP BY u.user_id
        HAVING COUNT(r.inviter_id) > 0
        ORDER BY profit DESC;
        """
    )
    await conn.close()
    return rows


async def get_help_stat(user_id: int):
    """
    Возвращает сводку по пользователю для поддержки/админа.

    Включает:
      - сколько дней пользователь в системе;
      - какие промокоды активировал;
      - какие у него сейчас активные VPN (даты и ссылки).

    :param user_id: Telegram ID пользователя.
    :return: Запись (`Record`) со сводной информацией.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        """
        SELECT
            date_part('day', NOW() - reg_time) AS reg_days,
            (
                SELECT string_agg(code, ',')
                FROM promo
                JOIN user_promo_used upu
                    ON promo.promo_id = upu.promo_id
                   AND upu.user_id = $1
            ) AS promo_codes,
            (
                SELECT concat(DATE(start_time), '/', DATE(end_time), '\n', subscription_url)
                FROM user_vpn
                WHERE user_id = $1
            ) AS active_servers
        FROM users
        WHERE user_id = $1;
        """,
        user_id
    )
    await conn.close()
    return row


async def update_limit_promo_discount(user_id: int):
    """
    Фиксирует дату использования лимитного промо/скидки пользователем.

    :param user_id: Telegram ID пользователя.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE users SET limit_promo_discount = NOW() WHERE user_id = $1",
        user_id
    )
    await conn.close()


async def set_approve_rules(user_id: int, status: bool):
    """
    Обновляет признак согласия пользователя с правилами.

    :param user_id: Telegram ID пользователя.
    :param status: True — согласен, False — не согласен.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE users SET approve_rules = $2 WHERE user_id = $1",
        user_id, status
    )
    await conn.close()


async def set_is_blocked(user_id: int, status: bool):
    """
    Блокирует или разблокирует пользователя.

    :param user_id: Telegram ID пользователя.
    :param status: True — заблокировать, False — разблокировать.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE users SET is_blocked = $2 WHERE user_id = $1",
        user_id, status
    )
    await conn.close()


async def set_is_blocked_many(user_ids: list[str], status: bool):
    """
    Массово блокирует/разблокирует пользователей.

    ВНИМАНИЕ: здесь используется строковая подстановка IN (...),
    поэтому предполагается, что список `user_ids` — уже очищенные,
    корректные ID (например, строки чисел).

    :param user_ids: Список ID пользователей в виде строк.
    :param status: Новый статус блокировки.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        f"UPDATE users SET is_blocked = $1 WHERE user_id IN ({','.join(user_ids)})",
        status
    )
    await conn.close()


async def delete_user_full(user_id: int):
    """
    Полностью удаляет пользователя и все связанные с ним записи.

    Удаляются зависимости из:
      - user_vpn
      - devices
      - orders
      - user_promo_used
      - user_mailing_promo
      - users

    Функция безопасно проверяет наличие таблиц в БД (через `to_regclass`)
    и не падает, если какая-то из них отсутствует.

    :param user_id: Telegram ID пользователя.
    """
    conn: Connection = await get_conn()

    async def safe_delete(table: str, where_sql: str, *params):
        """
        Удаляет записи из указанной таблицы, если она существует.

        :param table: Название таблицы (без схемы).
        :param where_sql: Условие WHERE, начинающееся с 'WHERE ...'.
        :param params: Параметры для подстановки в запрос.
        """
        exists = await conn.fetchval("SELECT to_regclass($1)::text", f"public.{table}")
        if exists is not None:
            await conn.execute(f"DELETE FROM {table} {where_sql}", *params)

    try:
        await safe_delete("user_vpn", "WHERE user_id = $1", user_id)
        await safe_delete("devices", "WHERE user_id = $1", user_id)
        await safe_delete("orders", "WHERE user_id = $1", user_id)
        await safe_delete("user_promo_used", "WHERE user_id = $1", user_id)
        await safe_delete("user_mailing_promo", "WHERE user_id = $1", user_id)
        await safe_delete("users", "WHERE user_id = $1", user_id)
    finally:
        await conn.close()
