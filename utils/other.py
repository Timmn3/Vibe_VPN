"""Модуль other содержит служебные функции приложения."""

import random
import string


def get_random_string(length):
    """Описание функции get_random_string."""
    letters = string.ascii_letters + string.digits
    random_string = ''.join(random.choice(letters) for _ in range(length))
    return random_string
