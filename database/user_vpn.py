"""Модуль `user_vpn` содержит функции для управления VPN-подписками пользователей,
их продлением, автоплатежами и техническими полями (subscription_url, inbound_tag и т.п.)."""

from asyncpg import Connection

from database import get_conn


async def get_user_vpn(user_id: int):
    """
    Возвращает одну (обычно первую по тарифу) VPN-запись пользователя.

    Полезно, если у пользователя один тариф или нужно взять «какой-то» активный.

    :param user_id: Telegram ID пользователя.
    :return: Запись (`Record`) из таблицы `user_vpn` или None.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "SELECT * FROM user_vpn WHERE user_id = $1 ORDER BY tariff",
        user_id
    )
    await conn.close()
    return row


async def get_user_vpns(user_id: int):
    """
    Возвращает все VPN-записи пользователя (если у него несколько тарифов).

    :param user_id: Telegram ID пользователя.
    :return: Список записей (`Record`) из таблицы `user_vpn`.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        "SELECT * FROM user_vpn WHERE user_id = $1 ORDER BY tariff",
        user_id
    )
    await conn.close()
    return rows


async def get_user_vpn_by_tariff(user_id: int, tariff: str):
    """
    Возвращает VPN-запись пользователя для конкретного тарифа.

    :param user_id: Telegram ID пользователя.
    :param tariff: Название тарифа (например, 'base', 'pro').
    :return: Запись (`Record`) или None.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "SELECT * FROM user_vpn WHERE user_id = $1 AND tariff = $2",
        user_id, tariff
    )
    await conn.close()
    return row


async def add_user_vpn(
    user_id: int,
    end_time,
    promo_id: int | None = None,
    is_free: bool = False,
    yookassa_payment_method: str | None = None,
    tariff: str | None = None,
):
    """
    Создает новую VPN-запись пользователя.

    :param user_id: Telegram ID пользователя.
    :param end_time: Дата и время окончания подписки.
    :param promo_id: ID использованного промокода.
    :param is_free: Признак, что подписка бесплатная.
    :param yookassa_payment_method: Способ оплаты YooKassa (для автоплатежей).
    :param tariff: Название тарифа.
    :return: Созданная запись (`Record`) из `user_vpn`.
    """
    conn: Connection = await get_conn()
    row = await conn.fetchrow(
        "INSERT INTO user_vpn(user_id, end_time, promo_id, is_free, yookassa_payment_method, tariff) "
        "VALUES ($1, $2, $3, $4, $5, $6) RETURNING *",
        user_id, end_time, promo_id, is_free, yookassa_payment_method, tariff
    )
    await conn.close()
    return row


async def set_subscription_url(user_id: int, tariff: str, subscription_url: str):
    """
    Устанавливает (или обновляет) ссылку подписки для конкретного тарифа пользователя.

    :param user_id: Telegram ID пользователя.
    :param tariff: Тариф, к которому относится подписка.
    :param subscription_url: URL подписки (сгенерированный Marzban/Xray).
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE user_vpn SET subscription_url = $2 WHERE user_id = $1 AND tariff = $3",
        user_id, subscription_url, tariff
    )
    await conn.close()


async def set_cancel_autopay_date(user_id: int):
    """
    Помечает у всех VPN-записей пользователя дату отключения автоплатежа как текущую.

    :param user_id: Telegram ID пользователя.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE user_vpn SET cancel_autopay_date = NOW() WHERE user_id = $1",
        user_id
    )
    await conn.close()


async def set_yokassa_payment_method(user_id: int, yookassa_payment_method: str, tariff: str | None = None):
    """
    Сохраняет способ оплаты YooKassa для пользователя (для автопродления).

    Если указан тариф — обновляет только одну запись. Если нет — все записи пользователя.

    :param user_id: Telegram ID пользователя.
    :param yookassa_payment_method: Метод/токен оплаты YooKassa.
    :param tariff: Опционально — тариф для обновления.
    """
    conn: Connection = await get_conn()
    query = "UPDATE user_vpn SET yookassa_payment_method = $2 WHERE user_id = $1"
    if tariff:
        query += " AND tariff = $3"
        await conn.execute(query, user_id, yookassa_payment_method, tariff)
    else:
        await conn.execute(query, user_id, yookassa_payment_method)
    await conn.close()


async def set_to_extend_discount(user_id: int, tariff: str, to_extend_discount):
    """
    Устанавливает дату/время, когда пользователю можно предложить скидку на продление.

    :param user_id: Telegram ID пользователя.
    :param tariff: Тариф, к которому относится скидка.
    :param to_extend_discount: Дата/время, когда надо предложить скидку.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE user_vpn SET to_extend_discount = $2 WHERE user_id = $1 AND tariff = $3",
        user_id, to_extend_discount, tariff
    )
    await conn.close()


async def set_extend_discount_is_used(user_id: int):
    """
    Помечает в таблице `users`, что пользователь уже использовал скидку на продление.

    (Сама скидка хранится у пользователя, а не в user_vpn.)
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE users SET extend_discount_is_used = TRUE WHERE user_id = $1",
        user_id
    )
    await conn.close()


async def set_end_time(user_id: int, tariff: str, end_time):
    """
    Обновляет дату окончания подписки и сбрасывает флаг уведомления.

    Это удобно при продлении — чтобы снова прислать уведомление перед окончанием.

    :param user_id: Telegram ID пользователя.
    :param tariff: Тариф пользователя.
    :param end_time: Новая дата окончания.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE user_vpn SET end_time = $1, is_notified = FALSE "
        "WHERE user_id = $2 AND tariff = $3",
        end_time, user_id, tariff
    )
    await conn.close()


async def set_is_free(user_id: int, tariff: str, status: bool):
    """
    Помечает подписку пользователя как бесплатную/платную.

    :param user_id: Telegram ID пользователя.
    :param tariff: Тариф.
    :param status: True — бесплатная, False — платная.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE user_vpn SET is_free = $1 WHERE user_id = $2 AND tariff = $3",
        status, user_id, tariff
    )
    await conn.close()


async def set_user_vpn_status(user_id: int, tariff: str, status: str):
    """
    Обновляет статус VPN-подписки (например, 'enabled', 'disabled').

    :param user_id: Telegram ID пользователя.
    :param tariff: Тариф пользователя.
    :param status: Новый статус.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE user_vpn SET status = $1 WHERE user_id = $2 AND tariff = $3",
        status, user_id, tariff
    )
    await conn.close()


async def get_user_vpn_expired_sub_time_autopay():
    """
    Возвращает VPN-записи, у которых подписка скоро истечёт и при этом включён автоплатёж.

    Условие:
      - end_time < now() + 10 часов
      - yookassa_payment_method IS NOT NULL
      - status = 'enabled'

    Это как раз кандидаты на автопродление.

    :return: Список записей (`Record`).
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """
        SELECT * FROM user_vpn
        WHERE end_time < NOW() + INTERVAL '10 hours'
          AND yookassa_payment_method IS NOT NULL
          AND status = 'enabled'
        """
    )
    await conn.close()
    return rows


async def add_autopay_attempt(user_id: int, tariff: str):
    """
    Увеличивает счётчик попыток автоплатежа и фиксирует время последней попытки.

    :param user_id: Telegram ID пользователя.
    :param tariff: Тариф, по которому делали попытку.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        """
        UPDATE user_vpn
        SET autopay_attempts = autopay_attempts + 1,
            last_autopay_try = NOW()
        WHERE user_id = $1 AND tariff = $2
        """,
        user_id, tariff
    )
    await conn.close()


async def get_user_vpn_one_day_expired_sub_time():
    """
    Возвращает подписки, которые закончатся примерно через сутки,
    и по которым ещё не отправлялось уведомление.

    Используется для напоминаний.

    :return: Список записей (`Record`).
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """
        SELECT * FROM user_vpn
        WHERE end_time BETWEEN (NOW() + INTERVAL '1 day' - INTERVAL '1 hour')
                           AND (NOW() + INTERVAL '1 day')
          AND is_notified = FALSE
        """
    )
    await conn.close()
    return rows


async def set_is_notified(user_id: int, tariff: str):
    """
    Помечает, что по этой подписке уже отправлено уведомление об окончании.

    :param user_id: Telegram ID пользователя.
    :param tariff: Тариф.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE user_vpn SET is_notified = TRUE WHERE user_id = $1 AND tariff = $2",
        user_id, tariff
    )
    await conn.close()


async def get_user_vpn_expired_sub_time():
    """
    Возвращает подписки, у которых срок уже истёк и автоплатёж не подключён.

    :return: Список записей (`Record`).
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """
        SELECT * FROM user_vpn
        WHERE end_time < NOW()
          AND yookassa_payment_method IS NULL
          AND status = 'enabled'
        """
    )
    await conn.close()
    return rows


async def get_user_vpn_no_expired_sub_time():
    """
    Возвращает все активные подписки (end_time > now()) у которых есть subscription_url.

    Это удобно, чтобы, например, отдать пользователю только рабочие конфиги.

    :return: Список записей (`Record`).
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        "SELECT * FROM user_vpn WHERE end_time > NOW() AND subscription_url IS NOT NULL"
    )
    await conn.close()
    return rows


async def get_user_vpn_with_null_sub_url():
    """
    Возвращает подписки, у которых не заполнена ссылка подписки.

    Полезно для фонового скрипта, который должен дописать subscription_url.

    :return: Список записей (`Record`).
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        "SELECT * FROM user_vpn WHERE subscription_url IS NULL"
    )
    await conn.close()
    return rows


# === BALANCER HELPERS ===

async def set_inbound_tag(user_id: int, tariff: str, tag: str):
    """
    Привязывает к VPN-подписке пользователя inbound-тег (маршрут в Xray/Marzban).

    Это используется при балансировке по inbound'ам на нодах.

    :param user_id: Telegram ID пользователя.
    :param tariff: Тариф, к которому относится подписка.
    :param tag: Имя inbound'а.
    """
    conn: Connection = await get_conn()
    await conn.execute(
        "UPDATE user_vpn SET inbound_tag = $3 WHERE user_id = $1 AND tariff = $2",
        user_id, tariff, tag
    )
    await conn.close()


async def get_active_counts_by_inbound_tag() -> dict[str, int]:
    """
    Возвращает словарь вида {inbound_tag: count_active}.

    Активными считаются записи, у которых:
      - end_time > NOW()
      - inbound_tag не NULL

    :return: Словарь по inbound'ам с количеством активных пользователей.
    """
    conn: Connection = await get_conn()
    rows = await conn.fetch(
        """
        SELECT inbound_tag, COUNT(*)::int AS cnt
        FROM user_vpn
        WHERE end_time > NOW()
        GROUP BY inbound_tag
        """
    )
    await conn.close()
    return {r["inbound_tag"]: r["cnt"] for r in rows if r["inbound_tag"]}
