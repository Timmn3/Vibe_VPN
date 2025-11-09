"""Модуль time_funcs содержит служебные функции приложения."""

from datetime import datetime, timedelta


def get_now(days=0):
    """Описание функции get_now."""
    return datetime.now() + timedelta(days=days)


def datetime_to_date_str(my_time):
    """Описание функции datetime_to_date_str."""
    return my_time.strftime("%d.%m.%Y")
