from __future__ import annotations

import logging

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models.author import Author
from app.models.book import Book
from app.repositories.authors import AuthorRepository
from app.repositories.books import BookRepository
from app.schemas.author import AuthorRead
from app.schemas.book import BookCreate, BookRead, BookUpdate
from app.schemas.common import Page

logger = logging.getLogger(__name__)


class BookService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = BookRepository(db)
        self.authors = AuthorRepository(db)

    def list(
        self,
        *,
        q: str | None,
        author_id: int | None,
        year_from: int | None,
        year_to: int | None,
        sort: str,
        page: int,
        size: int,
    ) -> Page[BookRead]:
        total = self.repo.count(q=q, author_id=author_id, year_from=year_from, year_to=year_to)
        rows = self.repo.list(
            q=q,
            author_id=author_id,
            year_from=year_from,
            year_to=year_to,
            sort=sort,
            offset=(page - 1) * size,
            limit=size,
        )
        items = [self._to_read(*row) for row in rows]
        return Page(
            items=items, total=total, page=page, size=size, pages=(total + size - 1) // size
        )

    def get(self, book_id: int) -> BookRead:
        row = self.repo.get_with_rating(book_id)
        if row is None:
            raise NotFoundError("Книга не найдена")
        return self._to_read(*row)

    def create(self, payload: BookCreate) -> BookRead:
        book = Book(
            title=payload.title,
            publication_year=payload.publication_year,
            isbn=payload.isbn,
            description=payload.description,
        )
        book.authors = self._load_authors(payload.author_ids)
        self.repo.add(book)
        try:
            self.db.commit()
        except IntegrityError as err:
            self.db.rollback()
            raise ConflictError("Книга с таким ISBN уже существует") from err
        logger.info("Книга создана: id=%s title=%r", book.id, book.title)
        return self.get(book.id)

    def update(self, book_id: int, payload: BookUpdate) -> BookRead:
        book = self.repo.get(book_id)
        if book is None:
            raise NotFoundError("Книга не найдена")

        data = payload.model_dump(exclude_unset=True)
        author_ids = data.pop("author_ids", None)
        if author_ids is not None:
            book.authors = self._load_authors(author_ids)
        for field, value in data.items():
            setattr(book, field, value)

        try:
            self.db.commit()
        except IntegrityError as err:
            self.db.rollback()
            raise ConflictError("Книга с таким ISBN уже существует") from err
        logger.info("Книга обновлена: id=%s", book_id)
        return self.get(book_id)

    def delete(self, book_id: int) -> None:
        book = self.repo.get(book_id)
        if book is None:
            raise NotFoundError("Книга не найдена")
        self.repo.delete(book)
        self.db.commit()
        logger.info("Книга удалена: id=%s (рецензии удалены каскадом)", book_id)

    def _load_authors(self, author_ids: list[int]) -> list[Author]:
        authors = self.authors.get_by_ids(author_ids)
        if len(authors) != len(set(author_ids)):
            raise BusinessRuleError("Некоторые авторы не найдены")
        return authors

    @staticmethod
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
