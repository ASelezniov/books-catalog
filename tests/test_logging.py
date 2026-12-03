import logging

from app.logging_config import HANDLER_NAME, setup_logging
from app.schemas.author import AuthorCreate
from app.services.authors import AuthorService


def test_setup_logging_idempotent_and_level():
    setup_logging("DEBUG")
    setup_logging("DEBUG")
    root = logging.getLogger()
    assert root.level == logging.DEBUG
    assert sum(handler.name == HANDLER_NAME for handler in root.handlers) == 1
    setup_logging("INFO")
    assert root.level == logging.INFO


def test_setup_logging_invalid_level_falls_back_to_info():
    setup_logging("NOT_A_LEVEL")
    assert logging.getLogger().level == logging.INFO


def test_service_logs_author_creation(db, caplog):
    with caplog.at_level(logging.INFO, logger="app.services.authors"):
        AuthorService(db).create(AuthorCreate(name="Логируемый автор"))
    assert any("Автор создан" in record.getMessage() for record in caplog.records)


def test_domain_error_logged(client, caplog):
    with caplog.at_level(logging.WARNING, logger="app.main"):
        response = client.get("/api/books/999999")
    assert response.status_code == 404
    assert any("404" in record.getMessage() for record in caplog.records)
