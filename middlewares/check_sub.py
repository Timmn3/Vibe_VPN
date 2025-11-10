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
    """Промежуточное ПО для проверки принятия соглашения и подписки на канал."""

    async def on_pre_process_update(self, update: Update, data: dict):
        """
        Обрабатывает апдейт до попадания в хэндлер.

        1. Определяет пользователя по message или callback_query.
        2. Обновляет флаг is_blocked в БД.
        3. Проверяет, принял ли пользователь Пользовательское соглашение.
           Если нет — отправляет сообщение с кнопкой "Принять" и останавливает дальнейшую обработку.
        4. При команде /start отправляет сообщение «Готовим VPN...» и сохраняет его в data.
        5. Проверяет подписку пользователя на канал. Если пользователь не подписан —
           отправляет приглашение подписаться и останавливает обработку.
        """

        # Получаем telegram-id пользователя из сообщения или callback-запроса
        if update.message:
            user_id = update.message.from_user.id
        elif update.callback_query:
            user_id = update.callback_query.from_user.id
        else:
            # Если нет ни message, ни callback_query — дальше ничего не делаем
            return

        # Получаем пользователя из БД
        user = await db.get_user(user_id)
        # На всякий случай сбрасываем флаг блокировки при любом новом апдейте
        await db.set_is_blocked(user_id, False)

        # Проверка принятия Пользовательского соглашения
        if user and not user["approve_rules"]:
            # Разрешаем только нажатие кнопки "approve_rules", чтобы пользователь мог принять соглашение
            if update.callback_query and update.callback_query.data == "approve_rules":
                return
            else:
                # Если соглашение не принято — отправляем ссылку и останавливаем обработку дальнейших хэндлеров
                await update.bot.send_message(
                    user_id,
                    "Для продолжения необходимо принять "
                    "<a href='https://telegra.ph/Instrukciya-i-usloviya-ispolzovaniya-Vibe-VPN-11-10'>"
                    "Пользовательское соглашение</a>",
                    reply_markup=user_kb.approve_rules,
                    disable_web_page_preview=True,
                )
                # Прерываем цепочку обработки апдейта
                raise CancelHandler()

        # # Обработка команды /start — показываем "Готовим VPN..."
        # try:
        #     # update.message может отсутствовать, поэтому оборачиваем в try/except
        #     if update.message.text and "/start" in update.message.text:
        #         preparing_message = await update.bot.send_message(
        #             user_id,
        #             "<b>Готовим VPN для вас, подождите...</b>",
        #             reply_markup=user_kb.menu,
        #         )
        #         # Сохраняем сообщение в data, чтобы потом можно было его отредактировать/удалить в хэндлере
        #         data["preparing_message"] = preparing_message
        #         return
        # except AttributeError:
        #     # Если у апдейта нет текстового сообщения — просто пропускаем этот блок
        #     pass

        # Проверка подписки пользователя на канал
        try:
            # Получаем статус пользователя в канале
            status: ChatMember = await update.bot.get_chat_member(CHANNEL_ID, user_id)
            # Если пользователь не подписан (status == "left")
            if status.status == "left":
                try:
                    # Пытаемся отправить сообщение с просьбой подписаться на канал
                    await update.bot.send_message(
                        user_id,
                        "Для продолжения необходимо подписаться на наш канал⤵️",
                        reply_markup=user_kb.our_channel,
                    )
                except aiogram.utils.exceptions.CantInitiateConversation:
                    # Бот не может начать диалог первым (например, пользователь ещё не писал боту)
                    pass
                # Останавливаем дальнейшую обработку апдейта
                raise CancelHandler()
        except ChatNotFound:
            # Если канал не найден (например, неверный CHANNEL_ID или бот не админ/не в канале) — молча игнорируем
            pass
