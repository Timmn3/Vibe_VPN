"""
Основной исполняемый модуль бота.
Инициализирует внешние зависимости, настраивает команды и запускает polling.
"""

from aiogram.types import BotCommand
from aiogram.utils import executor
from core.config_parser import YOOKASSA_SHOP_ID, YOOKASSA_TOKEN, ADMINS
from core.create_bot import dp, bot
from core.logging_config import log_bot_event
import database as db
import handlers
from yookassa import Configuration
from core.create_marzban import marzban_obj

Configuration.configure(YOOKASSA_SHOP_ID, YOOKASSA_TOKEN)


async def on_startup(_):
    """
    Выполнить подготовительные действия при старте бота.
    Создаёт таблицы в базе, настраивает команды и уведомляет разработчика.
    """
    await db.create_models()
    commands = [BotCommand(command='/start', description="Меню"),
                # BotCommand(command='/connect', description="Подключить VPN"),
                BotCommand(command='/account', description="Мой VPN"),
                BotCommand(command='/help', description="Помощь")]
    await bot.set_my_commands(commands)

    # 💬 Уведомление CODER при запуске
    coder_id = ADMINS[0]
    await bot.send_message(coder_id, "✅ Бот <b>VPN_Vibebot</b> запущен !")
    log_bot_event(
        "bot_startup",
        data={"commands": [cmd.command for cmd in commands]},
        source="system",
    )


if __name__ == "__main__":
    dp["marzban"] = marzban_obj
    executor.start_polling(dp, skip_updates=True, on_startup=on_startup)
