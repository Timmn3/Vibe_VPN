"""Отправка уведомлений об окончании подписки и отключение просроченных устройств."""

import asyncio

import database as db
from core.create_bot import bot
import keyboards.user as user_kb


async def main():
    """
    Найти VPN-подписки с истёкшим сроком и уведомить пользователей.
    После уведомления статус подписки переводится в "disabled".
    """
    user_vpns = await db.get_user_vpn_expired_sub_time()
    for user_vpn in user_vpns:
        try:
            await bot.send_message(user_vpn["user_id"], f"""Срок действия вашего VPN истек.

Для продления используйте кнопку ниже ⤵️""", reply_markup=user_kb.get_buy_vpn(False))
        except Exception as e:
            pass

        await db.set_user_vpn_status(user_vpn["user_id"], user_vpn["tariff"], 'disabled')
        await asyncio.sleep(0.1)

    session = await bot.get_session()
    await session.close()


if __name__ == '__main__':
    asyncio.run(main())
