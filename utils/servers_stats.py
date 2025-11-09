"""Модуль servers_stats содержит служебные функции приложения."""

from __future__ import annotations

from typing import Iterable, Mapping

from database.servers import get_servers_stats_detailed


def _flag_from_code(code: str | None) -> str:
    """
    Возвращает флаг по двухбуквенному коду страны (DE -> 🇩🇪).
    Если кода нет — пустая строка.
    """
    if not code:
        return ""
    code = code.strip().upper()
    # Преобразуем A..Z -> Региональные индикаторы (U+1F1E6..U+1F1FF)
    base = 0x1F1E6
    try:
        return "".join(chr(base + (ord(ch) - ord("A"))) for ch in code if "A" <= ch <= "Z")
    except Exception:
        return ""


def _checkmark(is_active: bool | None) -> str:
    """
    Возвращает галочку/крестик по активности сервера.
    """
    return "✅" if is_active else "❌"


def _line(idx: int, row: Mapping, brand_name: str) -> str:
    """
    Формирует одну строку вида:
    1.  ✅ 🇩🇪 Германия 2 - Green VPN🛡️ - 79.137.203.200 - 198/1500
    """
    country_name = row.get("country_name") or ""
    country_code = row.get("country_code") or ""
    server_ip = row.get("server_ip") or "—"
    devices_count = int(row.get("devices_count") or 0)
    max_devices = int(row.get("max_devices") or 0)
    is_active = bool(row.get("is_active"))

    status = _checkmark(is_active)

    load_part = f"{devices_count}/{max_devices}" if max_devices > 0 else f"{devices_count}"

    return f"{idx}.  {status} {country_name} - {brand_name} - {server_ip} - {load_part}"


async def get_servers_stats_text(brand_name: str = "Green VPN🛡️") -> str:
    """
    Возвращает готовый текст для сообщения Телеграм «Загруженность серверов».
    Данные берём из БД через database.servers.get_servers_stats_detailed().
    """
    rows: Iterable[Mapping] = await get_servers_stats_detailed()

    header = "Загруженность серверов:\n"
    if not rows:
        return header + "\nНет данных по серверам."

    lines = []
    for i, row in enumerate(rows, start=1):
        lines.append(_line(i, row, brand_name))

    return header + "\n".join(lines)
