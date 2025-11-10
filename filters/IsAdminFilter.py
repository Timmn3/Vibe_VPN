"""Модуль `IsAdminFilter` содержит кастомный фильтр aiogram для проверки,
является ли пользователь администратором бота.
"""

from typing import Union

from aiogram import types
from aiogram.dispatcher.filters import BoundFilter

from core.config_parser import ADMINS
import database as db


class IsAdminFilter(BoundFilter):
    """
    Фильтр для хэндлеров aiogram, позволяющий ограничивать доступ только администраторам.

    Использование:
        @dp.message_handler(is_admin=True)
        async def admin_only(message: Message):
            ...

    Фильтр сверяет Telegram ID пользователя со списком ADMINS из конфигурации.
    """
    key = "is_admin"

    def __init__(self, is_admin: bool):
        """
        Инициализирует фильтр с ожидаемым значением признака администратора.

        :param is_admin: Если True — хэндлер сработает только для админа,
                         если False — только для не-админа.
        """
        self.global_admin = is_admin

    async def check(self, obj: Union[types.Message, types.CallbackQuery]):
        """
        Проверяет, соответствует ли пользователь требуемому админ-статусу.

        :param obj: Объект апдейта (Message или CallbackQuery).
        :return: True, если условие подходит для хэндлера, иначе False.
        """
        user = obj.from_user
        if user.id in ADMINS:
            return self.global_admin is True
        return self.global_admin is False
