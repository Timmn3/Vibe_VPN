"""Модуль admin содержит служебные функции приложения."""

from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, \
    ReplyKeyboardRemove

mailing = InlineKeyboardMarkup(row_width=2).add(
    InlineKeyboardButton("Да, начать рассылку", callback_data="start_mailing"),
    InlineKeyboardButton("Нет", callback_data="stop_mailing"))

cancel = ReplyKeyboardMarkup(resize_keyboard=True).add(KeyboardButton("Отмена"))

admin_menu = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("Загруженность серверов", callback_data="servers_stats"),
    InlineKeyboardButton("Активные ВПН соединения", callback_data="devices_stats"),
    InlineKeyboardButton("Реферальная программа", callback_data="ref_stats"),
    InlineKeyboardButton("Промокоды", callback_data="promo_stats"),
    InlineKeyboardButton("Бонус ссылки", callback_data="urls_stats")
)
txt_ref_stats = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("Показать всех", callback_data="txt_ref_stats"))

promos = InlineKeyboardMarkup(row_width=1).add(InlineKeyboardButton("Создать промокод", callback_data="new_promo"))
create_promo = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("Да", callback_data="create_promo"),
    InlineKeyboardButton("Нет", callback_data="create_promo")
)

delete_users = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("ДА, я уверен", callback_data="action_delete_users:accept"),
    InlineKeyboardButton("Отменить", callback_data="action_delete_users:cancel"))


def get_promos():
    """Описание функции get_promos."""
    kb = InlineKeyboardMarkup(row_width=1)
    for promo in promos:
        kb.add(InlineKeyboardButton)


cancel_btn = InlineKeyboardButton("Отмена", callback_data="cancel")
back_btn = InlineKeyboardButton("Назад", callback_data="back")


class Mailing:
    """Описание класса Mailing."""
    control_btns = [back_btn, cancel_btn]

    text = InlineKeyboardMarkup().add(
        cancel_btn
    )
    photo = InlineKeyboardMarkup(row_width=1).add(
        InlineKeyboardButton("Без изображения", callback_data="no_photo"),
        *control_btns
    )
    btn_type = InlineKeyboardMarkup(row_width=1).add(
        InlineKeyboardButton("Неделя за 1₽", callback_data="week_one_rub"),
        InlineKeyboardButton("Ссылка", callback_data="link"),
        InlineKeyboardButton("Без кнопки", callback_data="no_btn"),
        *control_btns
    )
    btn_text = InlineKeyboardMarkup(row_width=1).add(
        *control_btns
    )
    btn_url = InlineKeyboardMarkup(row_width=1).add(
        *control_btns
    )

    users = InlineKeyboardMarkup(row_width=1).add(
        InlineKeyboardButton("Все пользователи", callback_data="all"),
        InlineKeyboardButton("С активным VPN", callback_data="with_vpn"),
        InlineKeyboardButton("Без активного VPN", callback_data="without_vpn"),
        *control_btns
    )

    preview = InlineKeyboardMarkup(row_width=1).add(
        InlineKeyboardButton("Отправить рассылку", callback_data="start"),
        *control_btns
    )

    @classmethod
    def get_link_btn(cls, text, url):
        """Описание функции get_link_btn."""
        return InlineKeyboardMarkup().add(
            InlineKeyboardButton(text, url=url)
        )

    @classmethod
    def get_week_one_rub_btn(cls, text):
        """Описание функции get_week_one_rub_btn."""
        return InlineKeyboardMarkup().add(
            InlineKeyboardButton(text, callback_data="test_week_one_rub")
        )
