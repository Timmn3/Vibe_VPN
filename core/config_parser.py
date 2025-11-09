"""
Загрузка и предоставление конфигурационных данных приложения из файла settings.ini.
Предоставляет константы и структуры для доступа к настройкам бота и биллинга.
"""

import configparser
import json

config = configparser.ConfigParser(interpolation=None)
config.read("settings.ini", encoding="utf-8")

TOKEN = config["settings"]["TOKEN"]
ADMINS = [int(admin) for admin in config["settings"]["admins"].split(",")]
CODER = int(config["settings"]["coder"])
BOT_URL = config["settings"]["bot_url"]
SERVER_URL = config["settings"]["server_url"]

SUPPORT_BOT_URL = config["settings"]["support_bot_url"]

CHANNEL_URL = config["channel"]["url"]
CHANNEL_ID = config["channel"]["id"]

shop_id_lava = config["payments"]["shop_id_lava"]
api_key_lava = config["payments"]["api_key_lava"]

streampay_api_key = config["payments"]["streampay_api_key"]

fkwallet_api_key = config["payments"]["fkwallet_api_key"]
fkwallet_wallet_id = config["payments"]["fkwallet_wallet_id"]

payok_shop_id = config["payments"]["payok_shop_id"]
payok_secret1 = config["payments"]["payok_secret1"]

freekassa_shop_id = config["payments"]["freekassa_shop_id"]
freekassa_secret1 = config["payments"]["freekassa_secret1"]

cryptomus_shop_id = config["payments"]["cryptomus_shop_id"]
cryptomus_secret1 = config["payments"]["cryptomus_secret1"]
cryptomus_secret_payout1 = config["payments"]["cryptomus_secret_payout1"]
callback_url = config["payments"]["callback_url"]
callback_payout_url = config["payments"]["callback_payout_url"]

vless_username = config["settings"]["vless_username"]
vless_password = config["settings"]["vless_password"]

YOOKASSA_SHOP_ID = int(config["payments"]["yookassa_shop_id"])
YOOKASSA_TOKEN = config["payments"]["yookassa_token"]

marzban_username = config["settings"]["marzban_username"]
marzban_password = config["settings"]["marzban_password"]

marzban_user_prefix = config["settings"]["marzban_user_prefix"]

servers_stats_token = config["settings"]["servers_stats_token"]

corporate_tariffs = {
    "month": {
        "days": 30,
        "price": {
            10: 30,
            50: 150,
            100: 300
        }
    },
    "half_year": {
        "days": 182,
        "price": {
            10: 180,
            50: 900,
            100: 1800
        }
    },
    "year": {
        "days": 365,
        "price": {
            10: 360,
            50: 1800,
            100: 3600
        }
    }
}


class DB:
    """Параметры подключения к базе данных PostgreSQL."""

    user = config["db"]["user"]
    password = config["db"]["password"]
    database = config["db"]["database"]
    host = config["db"]["host"]
    port = config["db"]["port"]


class FileIDs:
    """Хранилище идентификаторов файлов Telegram для медиа."""

    logo = config["file_ids"]["logo"]


vless_tags = {"NL": "VLESS TCP REALITY NL", "DE": "VLESS TCP REALITY SE"}
