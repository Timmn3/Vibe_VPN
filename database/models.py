"""Модуль `models` отвечает за инициализацию основных таблиц базы данных.

Содержит функцию `create_models`, создающую все необходимые таблицы приложения,
если они ещё не существуют.
"""

from asyncpg import Connection
from database import get_conn


async def create_models():
    """
    Создаёт все основные таблицы базы данных, если они отсутствуют.

    Функция используется при первом запуске приложения или при деплое новой версии.
    Она определяет структуры таблиц для пользователей, устройств, серверов,
    заказов, промокодов, рассылок и связанных данных.

    Таблицы:
        - users — данные пользователей.
        - devices — активные устройства пользователей.
        - user_vpn — информация о VPN-подписках.
        - deleted_devices — архив удалённых устройств.
        - countries — справочник стран.
        - servers — список серверов.
        - orders — заказы и платежи.
        - promo — промокоды и бонусные дни.
        - user_promo_used — использованные пользователями промокоды.
        - mailings — созданные рассылки.
        - user_mailing_promo — участие пользователей в промо-рассылках.

    Все операции выполняются асинхронно через соединение с PostgreSQL.
    """
    conn: Connection = await get_conn()

    # --- Пользователи ---
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS users(
            user_id BIGINT PRIMARY KEY,
            username VARCHAR(32),
            firstname VARCHAR(64),
            reg_time TIMESTAMP DEFAULT NOW(),
            inviter_id BIGINT,
            balance NUMERIC(1000, 2) DEFAULT 0,
            partner_balance NUMERIC(1000, 2) DEFAULT 0,
            use_trial_count SMALLINT DEFAULT 0,
            last_trial_time TIMESTAMP DEFAULT '1970-01-01',
            extend_discount_is_used BOOLEAN DEFAULT FALSE,
            approve_rules BOOLEAN DEFAULT FALSE,
            is_blocked BOOLEAN DEFAULT FALSE
        )
    """)

    # --- Активные устройства ---
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS devices(
            device_id SERIAL PRIMARY KEY,
            user_id BIGINT,
            server_id SMALLINT,
            start_time TIMESTAMP DEFAULT NOW(),
            end_time TIMESTAMP,
            has_auto_renewal BOOLEAN DEFAULT TRUE,
            is_free BOOLEAN,
            promo_id SMALLINT,
            is_notified BOOLEAN DEFAULT FALSE,
            yookassa_payment_method VARCHAR,
            to_extend_discount TIMESTAMP,
            cancel_autopay_date TIMESTAMP
        )
    """)

    # --- VPN-подписки ---
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS user_vpn(
            user_id BIGINT,
            subscription_url VARCHAR,
            start_time TIMESTAMP DEFAULT NOW(),
            end_time TIMESTAMP,
            is_free BOOLEAN,
            promo_id SMALLINT,
            is_notified BOOLEAN DEFAULT FALSE,
            yookassa_payment_method VARCHAR,
            to_extend_discount TIMESTAMP,
            cancel_autopay_date TIMESTAMP,
            last_autopay_try TIMESTAMP,
            autopay_attempts INTEGER DEFAULT 0,
            status VARCHAR DEFAULT 'enabled',
            tariff VARCHAR DEFAULT 'base'
        )
    """)

    # --- Архив удалённых устройств ---
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS deleted_devices(
            device_id INTEGER PRIMARY KEY,
            user_id BIGINT,
            server_id SMALLINT,
            start_time TIMESTAMP,
            end_time TIMESTAMP,
            has_auto_renewal BOOLEAN DEFAULT TRUE,
            is_free BOOLEAN,
            promo_id SMALLINT
        )
    """)

    # --- Страны ---
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS countries(
            country_id SMALLSERIAL PRIMARY KEY,
            country_code VARCHAR(3),
            country_name VARCHAR
        )
    """)

    # --- Сервера ---
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS servers(
            server_id SMALLSERIAL PRIMARY KEY,
            country_id SMALLINT,
            server_ip VARCHAR,
            is_active BOOLEAN,
            max_devices INTEGER,
            password VARCHAR,
            inbound_id INTEGER,
            bridge_port INTEGER
        )
    """)

    # --- Заказы ---
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS orders(
            order_id SERIAL,
            user_id BIGINT,
            order_type VARCHAR(7),
            price INTEGER,
            days INTEGER,
            pay_time TIMESTAMP,
            is_paid BOOLEAN DEFAULT FALSE,
            device_id INTEGER,
            payment_system VARCHAR,
            fields JSON,
            tariff VARCHAR
        )
    """)

    # --- Промокоды ---
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS promo(
            promo_id SERIAL,
            code VARCHAR(100),
            sub_days INTEGER
        )
    """)

    # --- Использованные промокоды ---
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS user_promo_used(
            user_id BIGINT,
            promo_id INTEGER
        )
    """)

    # --- Рассылки ---
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS mailings(
            mailing_id SERIAL,
            status VARCHAR DEFAULT 'work',
            creator_id BIGINT,
            mailing_type VARCHAR
        )
    """)

    # --- Участники промо-рассылок ---
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS user_mailing_promo(
            mailing_id INTEGER,
            user_id BIGINT
        )
    """)

    # --- Дополнительные поля ---
    await conn.execute("ALTER TABLE user_vpn ADD COLUMN IF NOT EXISTS inbound_tag TEXT")

    await conn.close()
