"""Создание отдельного клиента Marzban для использования вне aiogram."""

from marzban import MarzbanAPI, MarzbanTokenCache

from .config_parser import marzban_username, marzban_password, SERVER_URL

api = MarzbanAPI(base_url=f"https://{SERVER_URL}")
marzban_obj = {
    "api": api,
    "token": MarzbanTokenCache(
        client=api,
        username=marzban_username, password=marzban_password,
        token_expire_minutes=1440  # DEFAULT VALUE (Optional argument)
    )
}
