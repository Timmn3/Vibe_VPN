"""
Модуль logging_config задаёт единые настройки логгирования для бота.

Используется:
- общий лог по дням: logs/bot_YYYY-MM-DD.log
- отдельный лог действий пользователя: logs/actions/actions_YYYY-MM-DD.log

Логи пишутся в JSON-подобном виде одной строкой, чтобы потом их было проще парсить.
"""

import logging
import logging.handlers
from pathlib import Path
from datetime import datetime
import json

# Корневая папка для логов
LOGS_DIR = Path("logs")
ACTIONS_DIR = LOGS_DIR / "actions"
ERRORS_DIR = LOGS_DIR / "errors"

# Создаём папки, если их нет
for d in (LOGS_DIR, ACTIONS_DIR, ERRORS_DIR):
    d.mkdir(parents=True, exist_ok=True)


class JsonLineFormatter(logging.Formatter):
    """Форматтер, который пишет каждую запись логов одной JSON-строкой."""

    def format(self, record: logging.LogRecord) -> str:
        # базовые поля
        log_obj = {
            "ts": datetime.utcnow().isoformat(timespec="seconds") + "Z",  # время в UTC
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }

        # если мы передали extra={"tg_id": ..., "event": ..., "data": {...}}
        if hasattr(record, "tg_id"):
            log_obj["tg_id"] = record.tg_id
        if hasattr(record, "event"):
            log_obj["event"] = record.event
        if hasattr(record, "data"):
            log_obj["data"] = record.data

        # ошибки/трейс
        if record.exc_info:
            log_obj["exc_info"] = self.formatException(record.exc_info)

        return json.dumps(log_obj, ensure_ascii=False)


def get_file_handler(filename: Path) -> logging.Handler:
    """
    Возвращает файловый хендлер с ротацией по дням.
    Логи будут называться filename + дата.
    """
    handler = logging.handlers.TimedRotatingFileHandler(
        filename,
        when="midnight",     # ротация в полночь
        backupCount=14,      # храним 14 дней
        encoding="utf-8",
    )
    handler.setFormatter(JsonLineFormatter())
    return handler


def setup_logging() -> None:
    """
    Инициализирует три логгера:
    1) root — общий
    2) actions — для действий пользователя
    3) errors — для ошибок
    """
    # общий логгер
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    # пишем сразу в файл
    bot_log_file = LOGS_DIR / f"bot.log"
    root_file_handler = get_file_handler(bot_log_file)
    root_logger.addHandler(root_file_handler)

    # дублируем в консоль (для docker/papertrail)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(JsonLineFormatter())
    root_logger.addHandler(console_handler)

    # логгер действий пользователя
    actions_logger = logging.getLogger("actions")
    actions_logger.setLevel(logging.INFO)
    actions_file = ACTIONS_DIR / "actions.log"
    actions_logger.addHandler(get_file_handler(actions_file))
    # чтобы не дублировалось в root, можно отключить propagate
    actions_logger.propagate = False

    # логгер ошибок
    errors_logger = logging.getLogger("errors")
    errors_logger.setLevel(logging.ERROR)
    errors_file = ERRORS_DIR / "errors.log"
    errors_logger.addHandler(get_file_handler(errors_file))
    errors_logger.propagate = False


# Удобная функция, чтобы логировать действия из хендлеров
def log_user_action(tg_id: int, event: str, data: dict | None = None) -> None:
    """
    Логгирует действие пользователя в отдельный логгер "actions".
    :param tg_id: Telegram ID пользователя
    :param event: короткое имя события, например "open_menu" или "buy_vpn"
    :param data: доп. данные по событию
    """
    logger = logging.getLogger("actions")
    logger.info(
        f"{event}",
        extra={
            "tg_id": tg_id,
            "event": event,
            "data": data or {},
        },
    )
