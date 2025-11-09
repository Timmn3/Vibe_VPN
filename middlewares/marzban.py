from aiogram.dispatcher.middlewares import BaseMiddleware, LifetimeControllerMiddleware
from aiogram.types import Update


class MarzbanMiddleware(LifetimeControllerMiddleware):
    # инициализация
    def __init__(self, marzban_obj):
        super().__init__()
        self.marzban_obj = marzban_obj  # экземпляр класса Data

    # класс Data - self.data, мы передали этот аргумент при инициализации как data_obj, теперь можем его юзать
    async def pre_process(self, obj, data, *args):
        data['marzban'] = self.marzban_obj  # передаем экземпляр Data в аргументах хендлеров
