from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.exceptions import BusinessRuleError, ConflictError, DomainError, NotFoundError
from app.routers import authors, books, reviews

app = FastAPI(
    title="Каталог книг",
    description="Библиотека с рейтингами и рецензиями: книги, авторы, рецензии.",
    version="1.0.0",
)

ERROR_STATUS = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
    BusinessRuleError: status.HTTP_422_UNPROCESSABLE_CONTENT,
}


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    return JSONResponse(
        status_code=ERROR_STATUS.get(type(exc), status.HTTP_500_INTERNAL_SERVER_ERROR),
        content={"detail": str(exc)},
    )


app.include_router(books.router)
app.include_router(authors.router)
app.include_router(reviews.router)


@app.get("/api/health", tags=["service"])
def health():
    return {"status": "ok"}


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="static")
