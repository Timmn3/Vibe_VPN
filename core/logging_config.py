"""Единый модуль настройки логирования для бота.

Создаёт три класса журналов с суточной ротацией и форматом JSON в одну строку:

* ``logs/bot_YYYY-MM-DD.log``        — общий технический журнал.
* ``logs/actions/YYYY-MM-DD.log``    — действия пользователей.
* ``logs/errors/YYYY-MM-DD.log``     — исключения и ошибки.

Структура записи соответствует требованиям аналитики: ``ts``, ``level``,
``tg_id``, ``event``, ``data`` и ``source`` присутствуют всегда, что облегчает
поиск по ``tg_id`` и отправку логов в ELK/Loki.

В консоль при этом выводится компактный человекочитаемый формат,
а в файлах остаётся JSON.
"""

from __future__ import annotations

import json
import logging
import sys
from logging import Handler
from pathlib import Path
from datetime import datetime, date
import threading
from typing import Any, Dict, Optional


# Корневая папка для логов
LOGS_DIR = Path("logs")
ACTIONS_DIR = LOGS_DIR / "actions"
ERRORS_DIR = LOGS_DIR / "errors"

# Создаём папки, если их нет
for d in (LOGS_DIR, ACTIONS_DIR, ERRORS_DIR):
    d.mkdir(parents=True, exist_ok=True)


def _ensure_serializable(data: Any) -> Any:
    """Приводит ``data`` к JSON-совместимому виду."""

    if isinstance(data, dict):
        return {k: _ensure_serializable(v) for k, v in data.items()}
    if isinstance(data, (list, tuple, set)):
        return [_ensure_serializable(v) for v in data]
    if isinstance(data, (str, int, float, bool)) or data is None:
        return data
    return str(data)


class JsonLineFormatter(logging.Formatter):
    """Форматтер, который пишет каждую запись логов одной JSON-строкой."""

    def format(self, record: logging.LogRecord) -> str:
        event_name = getattr(record, "event", None)
        message = record.getMessage()
        if not event_name:
            event_name = message

        log_obj: Dict[str, Any] = {
            "ts": datetime.utcnow().replace(microsecond=0).isoformat(),
            "level": record.levelname,
            "tg_id": getattr(record, "tg_id", None),
            "event": event_name,
            "data": _ensure_serializable(getattr(record, "data", {})),
            "source": getattr(record, "source", "system"),
        }

        if message and event_name != message:
            log_obj["message"] = message

        if record.exc_info:
            log_obj["exc_info"] = self.formatException(record.exc_info)

        return json.dumps(log_obj, ensure_ascii=False)


class PrettyConsoleFormatter(logging.Formatter):
    """Форматтер для человекочитаемого вывода в консоль.

    Формат:
    2025-11-10 07:03:33 | INFO | bot_initialized | tg_id=None | source=system | data={...}
    """

    def format(self, record: logging.LogRecord) -> str:
        ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        level = record.levelname
        event = getattr(record, "event", None) or record.getMessage()
        tg_id = getattr(record, "tg_id", None)
        source = getattr(record, "source", "system")
        data = getattr(record, "data", None)

        parts = [
            ts,
            level,
            event,
        ]

        parts.append(f"tg_id={tg_id}")
        parts.append(f"source={source}")

        if data:
            safe_data = _ensure_serializable(data)
            parts.append(f"data={safe_data}")

        msg = " | ".join(str(p) for p in parts)

        if record.exc_info:
            msg = f"{msg}\n{self.formatException(record.exc_info)}"

        return msg


class DailyJsonFileHandler(Handler):
    """Файловый хендлер, создающий отдельный лог на каждый день."""

    def __init__(
        self,
        base_filename: Path,
        backup_count: int = 14,
        *,
        prefix: Optional[str] = None,
    ) -> None:
        super().__init__()
        self.base_filename = base_filename
        self.backup_count = backup_count
        self.prefix = prefix
        self._current_date: Optional[date] = None
        self._stream = None
        self._lock = threading.RLock()
        self.setFormatter(JsonLineFormatter())

    # --- Вспомогательные методы -------------------------------------------------
    def _build_filename(self, target_date: date) -> Path:
        if self.prefix is not None:
            stem = self.prefix
        else:
            stem = self.base_filename.stem
        suffix = self.base_filename.suffix or ".log"
        if stem:
            filename = f"{stem}_{target_date.isoformat()}{suffix}"
        else:
            filename = f"{target_date.isoformat()}{suffix}"
        return self.base_filename.with_name(filename)

    def _cleanup_old_files(self) -> None:
        if self.backup_count <= 0:
            return
        if self.prefix is not None:
            stem = self.prefix
        else:
            stem = self.base_filename.stem
        suffix = self.base_filename.suffix or ".log"
        if stem:
            pattern = f"{stem}_*{suffix}"
        else:
            pattern = f"*{suffix}"
        files = sorted(self.base_filename.parent.glob(pattern))
        if len(files) <= self.backup_count:
            return
        for old_file in files[: len(files) - self.backup_count]:
            try:
                old_file.unlink(missing_ok=True)
            except Exception:
                # Не препятствуем логированию, если удалить не получилось
                continue

    def _ensure_stream(self) -> None:
        today = datetime.utcnow().date()
        if self._current_date == today and self._stream is not None:
            return

        if self._stream is not None:
            try:
                self._stream.close()
            except Exception:
                pass

        self._current_date = today
        filename = self._build_filename(today)
        filename.parent.mkdir(parents=True, exist_ok=True)
        self._stream = filename.open("a", encoding="utf-8")
        self._cleanup_old_files()

    # --- API logging.Handler ----------------------------------------------------
    def emit(self, record: logging.LogRecord) -> None:  # noqa: D401 - стандартный метод
        try:
            msg = self.format(record)
            with self._lock:
                self._ensure_stream()
                assert self._stream is not None
                self._stream.write(msg + "\n")
                self._stream.flush()
        except Exception:
            self.handleError(record)

    def close(self) -> None:  # noqa: D401 - стандартный метод
        try:
            with self._lock:
                if self._stream is not None:
                    try:
                        self._stream.close()
                    except Exception:
                        pass
                    self._stream = None
        finally:
            super().close()


def _get_file_handler(filename: Path, *, prefix: Optional[str]) -> Handler:
    return DailyJsonFileHandler(filename, backup_count=14, prefix=prefix)


def setup_logging() -> None:
    """Инициализация корневых логгеров проекта."""

    root_logger = logging.getLogger()
    if getattr(root_logger, "_vibe_logging_configured", False):
        return

    for logger in (root_logger, logging.getLogger("actions"), logging.getLogger("errors")):
        logger.handlers.clear()

    root_logger.setLevel(logging.INFO)

    # Файловый хендлер с JSON
    root_file_handler = _get_file_handler(LOGS_DIR / "bot.log", prefix="bot")
    root_logger.addHandler(root_file_handler)

    # Консольный хендлер с человекочитаемым форматом
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(PrettyConsoleFormatter())
    root_logger.addHandler(console_handler)

    actions_logger = logging.getLogger("actions")
    actions_logger.setLevel(logging.INFO)
    actions_logger.addHandler(_get_file_handler(ACTIONS_DIR / "actions.log", prefix=""))
    actions_logger.propagate = False

    errors_logger = logging.getLogger("errors")
    errors_logger.setLevel(logging.ERROR)
    errors_logger.addHandler(_get_file_handler(ERRORS_DIR / "errors.log", prefix=""))
    errors_logger.propagate = False

    root_logger._vibe_logging_configured = True  # type: ignore[attr-defined]


def _make_extra(
    tg_id: Optional[int],
    event: str,
    data: Optional[Dict[str, Any]] = None,
    source: str = "system",
) -> Dict[str, Any]:
    return {
        "tg_id": tg_id,
        "event": event,
        "data": _ensure_serializable(data),
        "source": source,
    }


def log_user_action(
    tg_id: Optional[int],
    event: str,
    data: Optional[Dict[str, Any]] = None,
    *,
    source: str = "telegram",
) -> None:
    """Логирует действие пользователя в отдельный лог-файл ``actions``."""

    logger = logging.getLogger("actions")
    logger.info(event, extra=_make_extra(tg_id, event, data, source))


def log_bot_event(
    event: str,
    *,
    tg_id: Optional[int] = None,
    data: Optional[Dict[str, Any]] = None,
    source: str = "system",
    level: int = logging.INFO,
) -> None:
    """Логирует техническое событие бота в общий журнал."""

    logging.getLogger().log(level, event, extra=_make_extra(tg_id, event, data, source))


def log_error(
    event: str,
    *,
    tg_id: Optional[int] = None,
    data: Optional[Dict[str, Any]] = None,
    source: str = "system",
    exc: Optional[BaseException] = None,
) -> None:
    """Логирует ошибку в отдельный журнал ``errors`` с сохранением стека."""

    logger = logging.getLogger("errors")
    if exc is not None:
        exc_info = (exc.__class__, exc, exc.__traceback__)
    else:
        current_exc = sys.exc_info()
        exc_info = current_exc if current_exc[0] is not None else None
    logger.error(
        event,
        extra=_make_extra(tg_id, event, data, source),
        exc_info=exc_info,
    )
