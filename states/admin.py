"""Модуль admin содержит служебные функции приложения."""

from aiogram.dispatcher.filters.state import StatesGroup, State


class Mailing(StatesGroup):
    """Описание класса Mailing."""
    text = State()
    photo = State()
    btn_type = State()
    btn_text = State()
    btn_url = State()
    users = State()
    preview = State()
