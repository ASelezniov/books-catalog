"""Настройка логирования приложения: консоль (stdout) и файл с ротацией."""

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"
CONSOLE_HANDLER_NAME = "books-catalog-console"
FILE_HANDLER_NAME = "books-catalog-file"


def setup_logging(
    level: str = "INFO",
    log_file: str | None = "logs/app.log",
    max_bytes: int = 5_000_000,
    backup_count: int = 5,
) -> None:
    numeric_level = logging.getLevelNamesMapping().get(level.upper(), logging.INFO)

    root = logging.getLogger()
    root.setLevel(numeric_level)

    if not any(handler.name == CONSOLE_HANDLER_NAME for handler in root.handlers):
        # UTF-8, чтобы кириллица не терялась при перенаправлении stdout (Windows)
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        console = logging.StreamHandler(sys.stdout)
        console.set_name(CONSOLE_HANDLER_NAME)
        console.setFormatter(logging.Formatter(LOG_FORMAT))
        root.addHandler(console)

    for handler in list(root.handlers):
        if handler.name == FILE_HANDLER_NAME:
            root.removeHandler(handler)
            handler.close()
    if log_file:
        path = Path(log_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            path, maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8", delay=True
        )
        file_handler.set_name(FILE_HANDLER_NAME)
        file_handler.setFormatter(logging.Formatter(LOG_FORMAT))
        root.addHandler(file_handler)
