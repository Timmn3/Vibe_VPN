from aiogram.dispatcher.filters.state import StatesGroup, State


class UsePromo(StatesGroup):
    promo = State()


class OtherTopUp(StatesGroup):
    amount = State()


class WithdrawPhone(StatesGroup):
    phone = State()
    bank = State()
    
    
class WithdrawCrypto(StatesGroup):
    address = State()  
    currency = State()  
    network = State()  