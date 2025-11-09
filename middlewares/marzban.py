"""Модуль marzban содержит служебные функции приложения."""

from aiogram.dispatcher.middlewares import BaseMiddleware, LifetimeControllerMiddleware
from aiogram.types import Update


class MarzbanMiddleware(LifetimeControllerMiddleware):
    # инициализация
    """Описание класса MarzbanMiddleware."""
    def __init__(self, marzban_obj):
        """Описание функции __init__."""
        super().__init__()
        self.marzban_obj = marzban_obj  # экземпляр класса Data

    # класс Data - self.data, мы передали этот аргумент при инициализации как data_obj, теперь можем его юзать
    async def pre_process(self, obj, data, *args):
        """Описание функции pre_process."""
        data['marzban'] = self.marzban_obj  # передаем экземпляр Data в аргументах хендлеров
