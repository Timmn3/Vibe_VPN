"""Модуль print_file_id содержит служебные функции приложения."""

import logging
from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor
from core.config_parser import TOKEN

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher(bot)

@dp.message_handler(content_types=types.ContentTypes.PHOTO)
async def handle_photo(msg: types.Message):
    """Описание функции handle_photo."""
    fid = msg.photo[-1].file_id
    await msg.reply(f"file_id:\n{fid}")
    print(f"\n=== FILE_ID ===\n{fid}\n===============")

@dp.message_handler(commands=['start'])
async def handle_start(msg: types.Message):
    """Описание функции handle_start."""
    await msg.answer("Пришли мне *фото*, я верну корректный file_id.", parse_mode="Markdown")

if __name__ == "__main__":
    executor.start_polling(dp, skip_updates=True)
