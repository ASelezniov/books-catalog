from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.deps import DbSession
from app.models.author import Author
from app.models.book import book_authors
from app.schemas.author import AuthorCreate, AuthorRead, AuthorUpdate
from app.schemas.common import Page

router = APIRouter(prefix="/api/authors", tags=["authors"])


def _book_count_subquery():
    return (
        select(
            book_authors.c.author_id.label("author_id"),
            func.count(book_authors.c.book_id).label("book_count"),
        )
        .group_by(book_authors.c.author_id)
        .subquery()
    )


def _to_read(author: Author, book_count) -> AuthorRead:
    return AuthorRead(id=author.id, name=author.name, bio=author.bio, book_count=book_count or 0)


@router.get("", response_model=Page[AuthorRead])
def list_authors(
    db: DbSession,
    q: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
):
    filters = []
    if q:
        filters.append(Author.name.ilike(f"%{q}%"))

    total = db.scalar(
        select(func.count()).select_from(select(Author.id).where(*filters).subquery())
    )

    counts = _book_count_subquery()
    stmt = (
        select(Author, counts.c.book_count)
        .outerjoin(counts, Author.id == counts.c.author_id)
        .where(*filters)
        .order_by(Author.name, Author.id)
        .offset((page - 1) * size)
        .limit(size)
    )
    items = [_to_read(*row) for row in db.execute(stmt).all()]
    return Page(items=items, total=total, page=page, size=size, pages=(total + size - 1) // size)


@router.get("/{author_id}", response_model=AuthorRead)
def get_author(author_id: int, db: DbSession):
    counts = _book_count_subquery()
    row = db.execute(
        select(Author, counts.c.book_count)
        .outerjoin(counts, Author.id == counts.c.author_id)
        .where(Author.id == author_id)
    ).first()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Автор не найден")
    return _to_read(*row)


@router.post("", response_model=AuthorRead, status_code=status.HTTP_201_CREATED)
def create_author(payload: AuthorCreate, db: DbSession):
    author = Author(name=payload.name, bio=payload.bio)
    db.add(author)
    try:
        db.commit()
    except IntegrityError as err:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Автор с таким именем уже существует"
        ) from err
    return _to_read(author, 0)


@router.patch("/{author_id}", response_model=AuthorRead)
def update_author(author_id: int, payload: AuthorUpdate, db: DbSession):
    author = db.get(Author, author_id)
    if author is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Автор не найден")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(author, field, value)
    try:
        db.commit()
    except IntegrityError as err:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Автор с таким именем уже существует"
        ) from err
    return get_author(author_id, db)


@router.delete("/{author_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_author(author_id: int, db: DbSession):
    author = db.get(Author, author_id)
    if author is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Автор не найден")
    has_books = db.scalar(
        select(func.count()).select_from(book_authors).where(book_authors.c.author_id == author_id)
    )
    if has_books:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Нельзя удалить автора: у него есть книги в каталоге",
        )
    db.delete(author)
    db.commit()
