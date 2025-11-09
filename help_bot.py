from aiogram.dispatcher.filters import Text
from aiogram.utils import executor

import database as db
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import Dispatcher

from aiogram import Bot, types
import logging

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')
log = logging.getLogger("logs")

stor = MemoryStorage()
bot = Bot(token="BOT_TOKEN_PLACEHOLDER", parse_mode="HTML")
dp = Dispatcher(bot, storage=stor)
admin_chat_id = -1001978100603
coder_id = 1089138631


@dp.message_handler(commands="start")
async def cmd_start(message: types.Message):
    await message.answer("Для поиска пользователя введите user_id в формате #id123456789")


@dp.message_handler(Text(startswith="#id"))
async def find(message: types.Message):
    try:
        user_id = int(message.text.replace("#id", ""))
    except ValueError:
        return await message.answer("Введите корректный user_id")
    if user_id <= 0:
        return await message.answer("Введите корректный user_id")

    stat = await db.get_help_stat(user_id)
    if stat is None:
        return await message.answer("Пользователь не найден")
    await message.answer(f"""ID: <code>{user_id}</code>
Кол-во дней с нами: {int(stat["reg_days"])}
Активированные промокоды: {stat["promo_codes"]}
VPN:
{stat["active_servers"]}""")

async def on_startup(_):
    await bot.send_message(coder_id, "✅ Бот <b>DUB VPN | Поддержка</b> запущен!")



if __name__ == "__main__":
    executor.start_polling(dp, skip_updates=True, on_startup=on_startup)
