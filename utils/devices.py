"""Модуль devices содержит служебные функции приложения."""

import requests.exceptions
from aiogram import Bot

from core.config_parser import FileIDs
from keyboards import user as user_kb
import database as db
from utils import time_funcs, vpn


async def change_device(new_server, old_server, device):
    """
    Переносит устройство пользователя на новый VPN-сервер.

    Алгоритм работы:
    1. Создаёт нового клиента (vless_id) на новом сервере с указанным inbound_id.
    2. Сохраняет обновлённый vless_id в базе данных.
    3. При наличии старого сервера — пытается удалить клиента на нём.
       Если удалить не удаётся (ошибка соединения или некорректный ответ) —
       возвращает строку "old_error".

    :param new_server: Словарь с параметрами нового сервера (ключи: server_ip, inbound_id и др.).
    :param old_server: Словарь с параметрами старого сервера или None, если его нет.
    :param device: Словарь с параметрами устройства (device_id, vless_id и др.).
    :return: "old_error" — если удаление старого клиента не удалось, иначе None.
    """
    vless_manager = await vpn.VLess.create(new_server["server_ip"])
    vless_id = await vless_manager.create_client(device["device_id"], new_server["inbound_id"])
    await db.set_vless_id(device["device_id"], vless_id)

    if old_server is not None:
        try:
            vless_manager = await vpn.VLess.create(old_server["server_ip"])
            await vless_manager.delete_client(device["vless_id"], old_server["inbound_id"])
        except:
            return "old_error"


URL_TEMPLATE = "vless://{vless_id}@{ip}:{port}?type=ws&path=%2F&host=&security=none#DUB_VPN_{country_name}"


async def get_vless_key_url(device):
    """
    Формирует ссылку подключения (VLESS-ключ) для конкретного устройства.

    1. Получает данные о сервере по его server_id.
    2. Проверяет наличие bridge_port:
       - если есть — использует фиксированный IP `37.48.253.119` и bridge_port;
       - если нет — использует основной IP сервера и порт 80.
    3. Возвращает корректно отформатированный VLESS-URL для клиента.

    :param device: Словарь с данными об устройстве (server_id, vless_id и др.).
    :return: Строка с VLESS-ссылкой для подключения.
    """
    server = await db.get_server_with_country(device["server_id"])
    if server["bridge_port"] is not None:
        port = server["bridge_port"]
        ip = "37.48.253.119"
    else:
        port = 80
        ip = server['server_ip']
    vless = URL_TEMPLATE.format(vless_id=device['vless_id'], ip=ip, port=port, country_name=server['country_name'])
    return vless
