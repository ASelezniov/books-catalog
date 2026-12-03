import logging

from app.logging_config import CONSOLE_HANDLER_NAME, setup_logging
from app.schemas.author import AuthorCreate
from app.services.authors import AuthorService


def test_setup_logging_idempotent_and_level():
    setup_logging("DEBUG")
    setup_logging("DEBUG")
    root = logging.getLogger()
    assert root.level == logging.DEBUG
    assert sum(handler.name == CONSOLE_HANDLER_NAME for handler in root.handlers) == 1
    setup_logging("INFO")
    assert root.level == logging.INFO


def test_setup_logging_invalid_level_falls_back_to_info():
    setup_logging("NOT_A_LEVEL")
    assert logging.getLogger().level == logging.INFO


def test_file_handler_writes(tmp_path):
    log_file = tmp_path / "app.log"
    setup_logging("INFO", log_file=str(log_file))
    logging.getLogger("app.file_test").info("проверка файлового лога")
    for handler in logging.getLogger().handlers:
        handler.flush()
    assert "проверка файлового лога" in log_file.read_text(encoding="utf-8")
    setup_logging("INFO")


def test_file_handler_rotation(tmp_path):
    log_file = tmp_path / "app.log"
    setup_logging("INFO", log_file=str(log_file), max_bytes=200, backup_count=2)
    logger = logging.getLogger("app.rotation_test")
    for i in range(30):
        logger.info("запись %d %s", i, "x" * 60)
    files = list(tmp_path.iterdir())
    assert log_file.exists()
    assert 2 <= len(files) <= 3  # основной файл + не более двух резервных копий
    setup_logging("INFO")


def test_service_logs_author_creation(db, caplog):
    with caplog.at_level(logging.INFO, logger="app.services.authors"):
        AuthorService(db).create(AuthorCreate(name="Логируемый автор"))
    assert any("Автор создан" in record.getMessage() for record in caplog.records)


def test_domain_error_logged(client, caplog):
    with caplog.at_level(logging.WARNING, logger="app.main"):
        response = client.get("/api/books/999999")
    assert response.status_code == 404
    assert any("404" in record.getMessage() for record in caplog.records)
