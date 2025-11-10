"""
Создание экземпляров бота, диспетчера и подключение промежуточных слоёв.
Также инициализирует клиента Marzban для управления VPN-пользователями.
"""

from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import Dispatcher

from .config_parser import TOKEN, SERVER_URL
from aiogram import Bot

from filters.IsAdminFilter import IsAdminFilter
import middlewares
import urllib3

from marzban import MarzbanAPI, MarzbanTokenCache
from .config_parser import marzban_username, marzban_password
from .logging_config import setup_logging, log_bot_event

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

setup_logging()

stor = MemoryStorage()
bot = Bot(token=TOKEN, parse_mode="HTML")
dp = Dispatcher(bot, storage=stor)
dp.filters_factory.bind(IsAdminFilter)
dp.middleware.setup(middlewares.UserActionLoggingMiddleware())
dp.middleware.setup(middlewares.CheckSubMiddleware())

api = MarzbanAPI(base_url=f"https://{SERVER_URL}")
marzban = {
    "api": api,
    "token": MarzbanTokenCache(
        client=api,
        username=marzban_username, password=marzban_password,
        token_expire_minutes=1440  # DEFAULT VALUE (Optional argument)
    )
}

dp.middleware.setup(middlewares.MarzbanMiddleware(marzban_obj=marzban))

log_bot_event(
    "bot_initialized",
    data={"middlewares": ["user_action_logging", "check_sub", "marzban"], "server_url": SERVER_URL},
    source="system",
)
