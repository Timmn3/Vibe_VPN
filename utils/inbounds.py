"""Модуль inbounds содержит служебные функции приложения."""

from typing import Optional, Dict, List

import database as db
from core.config_parser import vless_tags  # {"NL": "VLESS TCP REALITY NL", ...}

async def pick_inbound_tag_by_db() -> Optional[str]:
    """
    Выбрать inbound-тег с наименьшим числом активных пользователей.
    Активный = end_time > NOW().
    Рассматриваются только теги из config_parser.vless_tags (значения словаря).
    """
    allowed_tags: List[str] = list(vless_tags.values())
    if not allowed_tags:
        return None

    counts: Dict[str, int] = await db.get_active_counts_by_inbound_tag()
    # Заполним пропуски нулями и оставим только разрешённые
    prepared = {tag: counts.get(tag, 0) for tag in allowed_tags}

    # Минимальная загрузка — выбираем первый по порядку среди равных
    best_tag = min(prepared.items(), key=lambda kv: kv[1])[0]
    return best_tag
