"""Модуль subscription_filter содержит служебные функции приложения."""

import base64, httpx, hashlib
import database as db
from core.config_parser import SERVER_URL


def _urlsafe_b64_nopad(s: str) -> str:
    """Описание функции _urlsafe_b64_nopad."""
    return base64.urlsafe_b64encode(s.encode()).decode().rstrip("=")

async def _decode_subscription_text(raw: str) -> str:
    """
    Возвращает текст подписки. Если пришёл не base64, значит уже vless://… — отдаём как есть.
    """
    if "vless://" in raw:
        return raw
    s = raw.strip()
    for decode in (base64.b64decode, base64.urlsafe_b64decode):
        try:
            pad = '=' * ((4 - len(s) % 4) % 4)
            return decode(s + pad).decode("utf-8", "ignore")
        except Exception:
            pass
    return raw

async def _fetch_vless_lines(subscription_url: str, timeout: float = 8.0) -> list[str]:
    """Описание функции _fetch_vless_lines."""
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        r = await client.get(subscription_url)
        r.raise_for_status()
        text = await _decode_subscription_text(r.text)
    lines = [ln.strip() for ln in text.replace("\r", "").split("\n") if ln.strip()]
    return [ln for ln in lines if ln.startswith("vless://")]

def _stable_pick(items: list[str], key: str) -> str:
    """
    Детерминированный выбор по SHA-256: одинаковый key -> всегда один и тот же индекс.
    """
    h = hashlib.sha256(key.encode("utf-8")).hexdigest()
    idx = int(h, 16) % len(items)
    return items[idx]

async def get_single_subscription_for_user(user_id: int, tariff: str = "base") -> str | None:
    """
    Берёт user_vpn.subscription_url из БД, вытаскивает все vless://,
    выбирает ОДНУ строку детерминированно по user_id и
    возвращает НОВУЮ подписку (https://.com/sub/<b64>), где внутри только один сервер.
    """
    user_vpns = await db.get_user_vpns(user_id)
    uv = next((it for it in (user_vpns or []) if it.get("tariff") == tariff), None)
    if not uv or not uv.get("subscription_url"):
        return None
    try:
        vless_lines = await _fetch_vless_lines(uv["subscription_url"])
        if not vless_lines:
            return None
        line = vless_lines[0] if len(vless_lines) == 1 else _stable_pick(vless_lines, key=str(user_id))
        encoded = _urlsafe_b64_nopad(line)
        return f"https://{SERVER_URL}/sub/{encoded}"
    except Exception:
        return None

async def get_single_subscription_b64_for_user(user_id: int, tariff: str = "base") -> str | None:
    """
    То же самое, но возвращает только base64-urlsafe часть — удобно для твоего redirect.html?url=<...>
    """
    sub = await get_single_subscription_for_user(user_id, tariff=tariff)
    if not sub:
        return None
    return sub.rsplit("/", 1)[-1]
