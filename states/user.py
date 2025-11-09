"""Модуль user содержит служебные функции приложения."""

from aiogram.dispatcher.filters.state import StatesGroup, State


class UsePromo(StatesGroup):
    """Описание класса UsePromo."""
    promo = State()


class OtherTopUp(StatesGroup):
    """Описание класса OtherTopUp."""
    amount = State()


class WithdrawPhone(StatesGroup):
    """Описание класса WithdrawPhone."""
    phone = State()
    bank = State()
    
    
class WithdrawCrypto(StatesGroup):
    """Описание класса WithdrawCrypto."""
    address = State()  
    currency = State()  
    network = State()  
