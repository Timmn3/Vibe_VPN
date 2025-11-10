"""Модуль time_funcs содержит служебные функции приложения."""

from datetime import datetime, timedelta


def get_now(days=0):
    """
    Возвращает текущую дату и время с возможным сдвигом по дням.

    Используется для получения текущего времени или расчёта даты в будущем/прошлом.
    Например, `get_now(7)` вернёт дату и время через 7 дней от текущего момента.

    :param days: Количество дней для смещения (может быть отрицательным).
    :return: Объект datetime с учётом сдвига.
    """
    return datetime.now() + timedelta(days=days)


def datetime_to_date_str(my_time):
    """
    Преобразует объект datetime в строку формата "дд.мм.гггг".

    Пример:
        datetime_to_date_str(datetime(2025, 11, 10)) -> "10.11.2025"

    :param my_time: Объект datetime для форматирования.
    :return: Строка с датой в формате "дд.мм.гггг".
    """
    return my_time.strftime("%d.%m.%Y")
