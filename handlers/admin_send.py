"""Модуль admin_send содержит служебные функции приложения."""

# admin_send.py — рассылка без NATS/JetStream, отправка напрямую из админ-бота
from __future__ import annotations

import asyncio
from typing import Optional, Dict

from aiogram import Bot
from aiogram.dispatcher import FSMContext
from aiogram.types import Message, CallbackQuery
from aiogram.utils.exceptions import BadRequest
import aiogram.utils.exceptions

import database as db
import keyboards.admin as admin_kb
import keyboards.user as user_kb
from core.create_bot import dp
from states.admin import Mailing

# Карта состояний мастера рассылки
mailing_states = {
    "text": {
        "state": Mailing.text,
        "text": "Введите текст рассылки",
        "kb": admin_kb.Mailing.text
    },
    "photo": {
        "state": Mailing.photo,
        "text": "Отправьте изображение, которое будет прикреплено к сообщению",
        "kb": admin_kb.Mailing.photo
    },
    "btn_type": {
        "state": Mailing.btn_type,
        "text": "Выберите тип кнопки, которая будет прикреплена к сообщению:",
        "kb": admin_kb.Mailing.btn_type
    },
    "btn_text": {
        "state": Mailing.btn_text,
        "text": "Введите текст кнопки",
        "kb": admin_kb.Mailing.btn_text
    },
    "btn_url": {
        "state": Mailing.btn_url,
        "text": "Введите ссылку, на которую будет вести кнопка под сообщением:",
        "kb": admin_kb.Mailing.btn_url
    },
    "users": {
        "state": Mailing.users,
        "text": "Выберите категорию пользователей, которым придёт данное сообщение:",
        "kb": admin_kb.Mailing.users
    }
}


async def set_state(bot: Bot, state: FSMContext, state_id: str, msg_id: Optional[int] = None):
    """Показывает текст и клавиатуру для указанного шага и переключает FSM."""
    meta = mailing_states[state_id]
    if msg_id:
        await bot.edit_message_text(
            text=meta["text"], chat_id=state.user, reply_markup=meta["kb"], message_id=msg_id
        )
    else:
        await bot.send_message(chat_id=state.user, text=meta["text"], reply_markup=meta["kb"])
    await state.set_state(meta["state"])


@dp.message_handler(commands="mailing", is_admin=True)
async def enter_text(message: Message, state: FSMContext):
    """Описание функции enter_text."""
    await set_state(message.bot, state, "text")


@dp.callback_query_handler(
    state=[Mailing.text, Mailing.photo, Mailing.btn_type, Mailing.btn_text, Mailing.btn_url, Mailing.users, Mailing.preview],
    is_admin=True, text="cancel"
)
async def cancel_mailing(call: CallbackQuery, state: FSMContext):
    """Описание функции cancel_mailing."""
    await call.message.answer("Настройка рассылки отменена", reply_markup=user_kb.menu)
    await state.finish()


@dp.callback_query_handler(
    state=[Mailing.text, Mailing.photo, Mailing.btn_type, Mailing.btn_text, Mailing.btn_url, Mailing.users, Mailing.preview],
    text="back", is_admin=True
)
async def back_step(call: CallbackQuery, state: FSMContext):
    """Описание функции back_step."""
    current_state = (await state.get_state()).split(":")[1]
    if current_state == "photo":
        await set_state(call.bot, state, "text", call.message.message_id)
    elif current_state == "btn_type":
        await set_state(call.bot, state, "photo", call.message.message_id)
    elif current_state == "btn_text":
        await set_state(call.bot, state, "btn_type", call.message.message_id)
    elif current_state == "btn_url":
        await set_state(call.bot, state, "btn_text", call.message.message_id)
    elif current_state == "users":
        data = await state.get_data()
        if data["btn_type"] == "link":
            new_state = "btn_url"
        elif data["btn_type"] == "no_btn":
            new_state = "btn_type"
        else:
            new_state = "btn_text"
        await set_state(call.bot, state, new_state, call.message.message_id)
    elif current_state == "preview":
        await set_state(call.bot, state, "users", call.message.message_id)


@dp.message_handler(state=Mailing.text, is_admin=True)
async def set_text(message: Message, state: FSMContext):
    """Описание функции set_text."""
    await state.update_data(text=message.html_text)
    await set_state(message.bot, state, "photo")


@dp.callback_query_handler(state=Mailing.photo, text="no_photo", is_admin=True)
async def skip_photo(call: CallbackQuery, state: FSMContext):
    """Описание функции skip_photo."""
    await set_state(call.bot, state, "btn_type", call.message.message_id)


@dp.message_handler(state=Mailing.photo, content_types="photo", is_admin=True)
async def set_photo(message: Message, state: FSMContext):
    """Описание функции set_photo."""
    if message.photo:
        await state.update_data(photo=message.photo[-1].file_id)
        await set_state(message.bot, state, "btn_type")
    else:
        await message.answer("Пришлите фото!")


@dp.callback_query_handler(state=Mailing.btn_type, is_admin=True)
async def set_btn_type(call: CallbackQuery, state: FSMContext):
    """Описание функции set_btn_type."""
    await state.update_data(btn_type=call.data)
    if call.data == "no_btn":
        await set_state(call.bot, state, "users", call.message.message_id)
    else:
        await set_state(call.bot, state, "btn_text", call.message.message_id)


@dp.message_handler(state=Mailing.btn_text, is_admin=True)
async def set_btn_text(message: Message, state: FSMContext):
    """Описание функции set_btn_text."""
    await state.update_data(btn_text=message.text)
    data = await state.get_data()
    if data["btn_type"] == "week_one_rub":
        await set_state(message.bot, state, "users")
    else:
        await set_state(message.bot, state, "btn_url")


@dp.message_handler(state=Mailing.btn_url, is_admin=True)
async def set_btn_url(message: Message, state: FSMContext):
    """Описание функции set_btn_url."""
    btn_url = message.text
    try:
        # Быстрая проверка валидности ссылки через inline-кнопку
        msg = await message.answer("Проверка...", reply_markup=admin_kb.Mailing.get_link_btn("Проверка...", btn_url))
    except BadRequest:
        return await message.answer("Неверная ссылка!")
    await msg.delete()
    await state.update_data(btn_url=btn_url)
    await set_state(message.bot, state, "users")


@dp.callback_query_handler(state=Mailing.users, is_admin=True)
async def choose_users(call: CallbackQuery, state: FSMContext):
    """Описание функции choose_users."""
    user_type = call.data
    if user_type not in ["all", "with_vpn", "without_vpn"]:
        return
    await state.update_data(user_type=user_type)
    data = await state.get_data()

    # Превью сообщения
    if data["btn_type"] == "no_btn":
        kb = None
    elif data["btn_type"] == "week_one_rub":
        kb = admin_kb.Mailing.get_week_one_rub_btn(data["btn_text"])
    elif data["btn_type"] == "link":
        kb = admin_kb.Mailing.get_link_btn(data["btn_text"], data.get("btn_url", ""))

    if "photo" in data:
        await call.message.answer_photo(data["photo"], caption=data["text"], reply_markup=kb)
    else:
        await call.message.answer(data["text"], reply_markup=kb)

    user_type_text = {
        "all": "Все пользователи",
        "with_vpn": "С активным VPN",
        "without_vpn": "Без активного VPN"
    }

    # Подсчёт аудитории
    if user_type == "all":
        users = await db.get_users_without_block()
    elif user_type == "with_vpn":
        users = await db.get_users_with_vpn()
    else:
        users = await db.get_users_without_vpn()

    await call.message.answer(
        f"""Категория пользователей: {user_type_text[user_type]}
Количество пользователей: {len(users)}
Примерное время на отправку: ~{round((len(users) * 0.06) / 3600, 2)} ч.
Выберите действие:""",
        reply_markup=admin_kb.Mailing.preview
    )
    await Mailing.preview.set()
    await call.answer()


@dp.callback_query_handler(text="test_week_one_rub", is_admin=True, state="*")
async def test_week_one_rub(call: CallbackQuery, state: FSMContext):
    """Описание функции test_week_one_rub."""
    await call.answer("Здесь будет неделя за рубль", show_alert=True)


# === ПРЯМАЯ РАССЫЛКА БЕЗ NATS ===

async def _send_one(bot: Bot, user_id: int, text: str,
                    kb, photo_file_id: str | None) -> bool:
    """Возвращает True если отправлено, False если ошибка/блок."""
    try:
        if photo_file_id:
            await bot.send_photo(user_id, photo_file_id, caption=text, reply_markup=kb)
        else:
            await bot.send_message(user_id, text, reply_markup=kb)
        return True
    except (aiogram.utils.exceptions.BotBlocked,
            aiogram.utils.exceptions.UserDeactivated,
            aiogram.utils.exceptions.ChatNotFound):
        return False
    except Exception:
        return False


@dp.callback_query_handler(state=Mailing.preview, text="start", is_admin=True)
async def start_direct_broadcast(call: CallbackQuery, state: FSMContext):
    """
    Вместо публикации в NATS (как было раньше), рассылаем напрямую:
    1) Сохраняем запись о рассылке (для истории)
    2) Получаем список пользователей по выбору
    3) Идём по списку, отправляем сообщения, считаем итоги
    4) Показываем прогресс батчами и финальную сводку
    """
    data = await state.get_data()

    # Сохраняем запись о рассылке (тип нужен для аналитики)
    mailing_type = "week_one_rub" if data.get("btn_type") == "week_one_rub" else "base"
    mailing = await db.add_mailing(call.from_user.id, mailing_type)

    # Готовим клавиатуру
    if data["btn_type"] == "no_btn":
        kb = None
    elif data["btn_type"] == "week_one_rub":
        kb = admin_kb.Mailing.get_week_one_rub_btn(data["btn_text"])
    elif data["btn_type"] == "link":
        kb = admin_kb.Mailing.get_link_btn(data["btn_text"], data["btn_url"])
    else:
        kb = None

    # Получаем аудиторию
    user_type = data["user_type"]
    if user_type == "all":
        users = await db.get_users_without_block()
    elif user_type == "with_vpn":
        users = await db.get_users_with_vpn()
    else:
        users = await db.get_users_without_vpn()

    total = len(users)
    sent = 0
    failed = 0

    await call.message.answer(f"🚀 Начинаю рассылку.\nВсего пользователей: {total}")

    # Отправляем
    text = data["text"]
    photo = data.get("photo")

    # Показываем прогресс раз в N сообщений
    PROGRESS_EVERY = 200

    for idx, row in enumerate(users, start=1):
        ok = await _send_one(call.bot, row["user_id"], text, kb, photo)
        if ok:
            sent += 1
        else:
            failed += 1

        # лёгкая пауза, чтобы не упереться в лимиты
        await asyncio.sleep(0.05)

        if idx % PROGRESS_EVERY == 0 or idx == total:
            try:
                await call.message.answer(
                    f"Прогресс: {idx}/{total} · ✅ {sent} · ❌ {failed}"
                )
            except Exception:
                pass

    # Итог
    await call.message.answer(
        f"✅ Рассылка завершена\n\nВсего: {total}\nУспешно: {sent}\nОшибок: {failed}"
    )
    await state.finish()


# Команда отмены рассылки (теперь просто уведомляет, т.к. очереди нет)
@dp.message_handler(commands="cancel_mailing", is_admin=True)
async def cancel_noqueue(message: Message, state: FSMContext):
    """Описание функции cancel_noqueue."""
    await state.finish()
    await message.answer("Очереди больше нет — рассылка идёт напрямую. Текущая настройка мастера сброшена.")
