from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routers import authors, books, reviews

app = FastAPI(
    title="Каталог книг",
    description="Библиотека с рейтингами и рецензиями: книги, авторы, рецензии.",
    version="1.0.0",
)

app.include_router(books.router)
app.include_router(authors.router)
app.include_router(reviews.router)


@app.get("/api/health", tags=["service"])
def health():
    return {"status": "ok"}


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="static")
