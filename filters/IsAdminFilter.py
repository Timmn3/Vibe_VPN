"""Модуль IsAdminFilter содержит служебные функции приложения."""

from typing import Union

from aiogram import types
from aiogram.dispatcher.filters import BoundFilter

from core.config_parser import ADMINS
import database as db


class IsAdminFilter(BoundFilter):
    """Описание класса IsAdminFilter."""
    key = "is_admin"

    def __init__(self, is_admin: bool):
        """Описание функции __init__."""
        self.global_admin = is_admin

    async def check(self, obj: Union[types.Message, types.CallbackQuery]):
        """Описание функции check."""
        user = obj.from_user
        if user.id in ADMINS:
            return self.global_admin is True
        return self.global_admin is False
