import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.exceptions import BusinessRuleError, ConflictError, DomainError, NotFoundError
from app.logging_config import setup_logging
from app.routers import authors, books, reviews

setup_logging(
    settings.log_level,
    log_file=settings.log_file,
    max_bytes=settings.log_file_max_bytes,
    backup_count=settings.log_file_backup_count,
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Запуск приложения «%s» v%s", app.title, app.version)
    yield
    logger.info("Остановка приложения «%s»", app.title)


app = FastAPI(
    title="Каталог книг",
    description="Библиотека с рейтингами и рецензиями: книги, авторы, рецензии.",
    version="1.0.0",
    lifespan=lifespan,
)

ERROR_STATUS = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
    BusinessRuleError: status.HTTP_422_UNPROCESSABLE_CONTENT,
}


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    status_code = ERROR_STATUS.get(type(exc), status.HTTP_500_INTERNAL_SERVER_ERROR)
    logger.warning("%s %s -> %s: %s", request.method, request.url.path, status_code, exc)
    return JSONResponse(status_code=status_code, content={"detail": str(exc)})


app.include_router(books.router)
app.include_router(authors.router)
app.include_router(reviews.router)


@app.get("/api/health", tags=["service"])
def health():
    return {"status": "ok"}


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="static")
