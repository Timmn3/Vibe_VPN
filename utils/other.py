import random
import string


def get_random_string(length):
    """
    Генерирует случайную строку указанной длины.

    Строка состоит из латинских букв (в верхнем и нижнем регистре)
    и цифр. Используется для создания уникальных идентификаторов,
    промокодов, паролей и других временных токенов.

    :param length: Длина генерируемой строки.
    :return: Случайная строка из символов [a-zA-Z0-9].
    """
    letters = string.ascii_letters + string.digits
    random_string = ''.join(random.choice(letters) for _ in range(length))
    return random_string
