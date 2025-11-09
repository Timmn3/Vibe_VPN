"""Напоминание пользователям о скором завершении оплаченного периода VPN."""

import asyncio
import logging
from datetime import timedelta, datetime

import database as db
from core.config_parser import FileIDs
from core.create_bot import bot
from keyboards import user as user_kb
from utils import vpn

EXTEND_PRICE = 4


async def main():
    """
    Отправить пользователям сообщение с предложением продлить подписку за день до окончания.
    В случае успеха отметка о уведомлении ставится в базе.
    """
    user_vpns = await db.get_user_vpn_one_day_expired_sub_time()
    for user_vpn in user_vpns:
        try:
            await bot.send_photo(user_vpn["user_id"], FileIDs.logo,
                                 caption=f"""<i>У вас заканчивается оплаченный период использования VPN</i>

<b>Для продления выберите подходящий вариант</b>⤵️

<i>(Цена отображается с учётом Вашей персональной скидки)</i>""", reply_markup=user_kb.get_extend())
            await db.set_is_notified(user_vpn["user_id"], user_vpn["tariff"])
        except:
            pass


    session = await bot.get_session()
    await session.close()

if __name__ == '__main__':
    asyncio.run(main())
