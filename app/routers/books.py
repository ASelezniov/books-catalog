from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.deps import DbSession
from app.models.author import Author
from app.models.book import Book
from app.models.review import Review
from app.schemas.author import AuthorRead
from app.schemas.book import BookCreate, BookRead, BookUpdate
from app.schemas.common import Page

router = APIRouter(prefix="/api/books", tags=["books"])


def _rating_subquery():
    return (
        select(
            Review.book_id.label("book_id"),
            func.avg(Review.rating).label("avg_rating"),
            func.count(Review.id).label("review_count"),
        )
        .group_by(Review.book_id)
        .subquery()
    )


def _to_read(book: Book, avg_rating, review_count) -> BookRead:
    return BookRead(
        id=book.id,
        title=book.title,
        publication_year=book.publication_year,
        isbn=book.isbn,
        description=book.description,
        authors=[AuthorRead.model_validate(a) for a in book.authors],
        avg_rating=round(float(avg_rating), 2) if avg_rating is not None else None,
        review_count=review_count or 0,
    )


def _get_book_read(db: DbSession, book_id: int) -> BookRead:
    ratings = _rating_subquery()
    row = db.execute(
        select(Book, ratings.c.avg_rating, ratings.c.review_count)
        .outerjoin(ratings, Book.id == ratings.c.book_id)
        .where(Book.id == book_id)
        .options(selectinload(Book.authors))
    ).first()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Книга не найдена")
    return _to_read(*row)


def _load_authors(db: DbSession, author_ids: list[int]) -> list[Author]:
    authors = db.scalars(select(Author).where(Author.id.in_(author_ids))).all()
    if len(authors) != len(set(author_ids)):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Некоторые авторы не найдены")
    return list(authors)


@router.get("", response_model=Page[BookRead])
def list_books(
    db: DbSession,
    q: str | None = None,
    author_id: int | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    sort: Annotated[str, Query(pattern="^(-?title|-?year|-?rating)$")] = "title",
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 12,
):
    filters = []
    if q:
        filters.append(Book.title.ilike(f"%{q}%"))
    if author_id is not None:
        filters.append(Book.authors.any(Author.id == author_id))
    if year_from is not None:
        filters.append(Book.publication_year >= year_from)
    if year_to is not None:
        filters.append(Book.publication_year <= year_to)

    total = db.scalar(select(func.count()).select_from(select(Book.id).where(*filters).subquery()))

    ratings = _rating_subquery()
    sort_map = {
        "title": Book.title.asc(),
        "-title": Book.title.desc(),
        "year": Book.publication_year.asc(),
        "-year": Book.publication_year.desc(),
        "rating": ratings.c.avg_rating.asc().nulls_last(),
        "-rating": ratings.c.avg_rating.desc().nulls_last(),
    }
    stmt = (
        select(Book, ratings.c.avg_rating, ratings.c.review_count)
        .outerjoin(ratings, Book.id == ratings.c.book_id)
        .where(*filters)
        .options(selectinload(Book.authors))
        .order_by(sort_map[sort], Book.id)
        .offset((page - 1) * size)
        .limit(size)
    )
    items = [_to_read(*row) for row in db.execute(stmt).all()]
    return Page(items=items, total=total, page=page, size=size, pages=(total + size - 1) // size)


@router.get("/{book_id}", response_model=BookRead)
def get_book(book_id: int, db: DbSession):
    return _get_book_read(db, book_id)


@router.post("", response_model=BookRead, status_code=status.HTTP_201_CREATED)
def create_book(payload: BookCreate, db: DbSession):
    authors = _load_authors(db, payload.author_ids)
    book = Book(
        title=payload.title,
        publication_year=payload.publication_year,
        isbn=payload.isbn,
        description=payload.description,
    )
    book.authors = authors
    db.add(book)
    try:
        db.commit()
    except IntegrityError as err:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Книга с таким ISBN уже существует") from err
    return _get_book_read(db, book.id)


@router.patch("/{book_id}", response_model=BookRead)
def update_book(book_id: int, payload: BookUpdate, db: DbSession):
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Книга не найдена")

    data = payload.model_dump(exclude_unset=True)
    author_ids = data.pop("author_ids", None)
    if author_ids is not None:
        book.authors = _load_authors(db, author_ids)
    for field, value in data.items():
        setattr(book, field, value)

    try:
        db.commit()
    except IntegrityError as err:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Книга с таким ISBN уже существует") from err
    return _get_book_read(db, book_id)


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(book_id: int, db: DbSession):
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Книга не найдена")
    db.delete(book)
    db.commit()
