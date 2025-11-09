"""Модуль devices содержит служебные функции приложения."""

import requests.exceptions
from aiogram import Bot

from core.config_parser import FileIDs
from keyboards import user as user_kb
import database as db
from utils import time_funcs, vpn



async def change_device(new_server, old_server, device):
    """Описание функции change_device."""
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
    """Описание функции get_vless_key_url."""
    server = await db.get_server_with_country(device["server_id"])
    if server["bridge_port"] is not None:
        port = server["bridge_port"]
        ip = "37.48.253.119"
    else:
        port = 80
        ip = server['server_ip']
    vless = URL_TEMPLATE.format(vless_id=device['vless_id'], ip=ip, port=port, country_name=server['country_name'])
    return vless
