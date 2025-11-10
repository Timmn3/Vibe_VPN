"""Модуль check_sub содержит служебные функции приложения."""

import aiogram.utils.exceptions
from aiogram.dispatcher.handler import CancelHandler
from aiogram.dispatcher.middlewares import BaseMiddleware
from aiogram.types import Update, ChatMember
from aiogram.utils.exceptions import ChatNotFound
import database as db
from keyboards import user as user_kb
from core.config_parser import CHANNEL_ID, ADMINS, CODER


class CheckSubMiddleware(BaseMiddleware):
    """Описание класса CheckSubMiddleware."""
    async def on_pre_process_update(self, update: Update, data: dict):
        """Описание функции on_pre_process_update."""
        if update.message:
            user_id = update.message.from_user.id
        elif update.callback_query:
            user_id = update.callback_query.from_user.id
        else:
            return

        user = await db.get_user(user_id)
        await db.set_is_blocked(user_id, False)
        if user and not user["approve_rules"]:
            if update.callback_query and update.callback_query.data == "approve_rules":
                return
            else:
                await update.bot.send_message(
                    user_id,
                    "Для продолжения необходимо принять <a href='https://telegra.ph/Instrukciya-i-usloviya-ispolzovaniya-Vibe-VPN-11-10'>Пользовательское соглашение</a>",
                    reply_markup=user_kb.approve_rules, disable_web_page_preview=True
                )
                raise CancelHandler()

        try:
            if update.message.text and '/start' in update.message.text:
                preparing_message = await update.bot.send_message(
                    user_id,
                    "<b>Готовим VPN для вас, подождите...</b>",
                    reply_markup=user_kb.menu
                )
                data["preparing_message"] = preparing_message
                return
        except AttributeError:
            pass
        try:
            status: ChatMember = await update.bot.get_chat_member(CHANNEL_ID, user_id)
            if status.status == "left":
                try:
                    await update.bot.send_message(user_id, "Для продолжения необходимо подписаться на наш канал⤵️",
                                                  reply_markup=user_kb.our_channel)
                except aiogram.utils.exceptions.CantInitiateConversation:
                    pass
                raise CancelHandler()
        except ChatNotFound as e:
            pass
            print(e)
            await update.bot.send_message(CODER, "Проблема с каналом партнером")
