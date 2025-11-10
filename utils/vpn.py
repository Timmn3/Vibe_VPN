"""Модуль vpn содержит служебные функции приложения."""

import json
import json
import uuid

import aiohttp
from aiohttp import ClientTimeout
import logging
from core.config_parser import marzban_password, marzban_username


class VLess:
    """Описание класса VLess."""
    def __init__(self, server_ip):
        """Описание функции __init__."""
        self.cookies = None
        self.base_url = "http://" + server_ip + ":2154"

    async def request(self, method, url, **kwargs):
        """Описание функции request."""
        async with aiohttp.ClientSession() as session:
            for i in range(5):
                try:
                    async with session.request(method, self.base_url + url, timeout=ClientTimeout(5), **kwargs) as resp:
                        return resp
                except Exception as e:
                    logging.info(f"{e}")
                    continue

    @classmethod
    async def create(cls, server_ip):
        """Описание функции create."""
        self = VLess(server_ip)
        data = await self.request("POST", "/login", data={"username": marzban_username, "password": marzban_password})
        if not data:
            data = await self.request("POST", "/login", data={"username": marzban_username, "password": marzban_password})
        if not data:
            return "error"
        self.cookies = {"3x-ui": data.cookies.get("3x-ui")}
        return self

    async def create_client(self, device_id, inbound_id):
        """Описание функции create_client."""
        user_id = str(uuid.uuid4())
        async with aiohttp.ClientSession() as session:
            async with session.post(
                    f"{self.base_url}/panel/api/inbounds/addClient",
                    cookies=self.cookies,
                    timeout=ClientTimeout(5),
                    json={"id": inbound_id, "settings": json.dumps({"clients": [{
                        "id": user_id,
                        "flow": "",
                        "email": "w" + str(device_id),
                        "limitIp": 0,
                        "totalGB": 0,
                        "expiryTime": 0,
                        "enable": True,
                        "tgId": "",
                        "subId": "",
                        "reset": 0
                    }]})},
            ) as resp:
                print(resp.status)
        return user_id

    async def delete_client(self, vless_id, inbound_id):
        """Описание функции delete_client."""
        await self.request("POST", f"/panel/api/inbounds/{inbound_id}/delClient/{vless_id}", json={}, cookies=self.cookies)
