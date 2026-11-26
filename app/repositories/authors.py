from __future__ import annotations

from sqlalchemy import Row, func, select
from sqlalchemy.orm import Session

from app.models.author import Author
from app.models.book import book_authors

AuthorCountRow = Row[tuple[Author, int | None]]


class AuthorRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, author_id: int) -> Author | None:
        return self.db.get(Author, author_id)

    def get_by_ids(self, author_ids: list[int]) -> list[Author]:
        return list(self.db.scalars(select(Author).where(Author.id.in_(author_ids))).all())

    def get_with_book_count(self, author_id: int) -> AuthorCountRow | None:
        counts = self._book_count_subquery()
        return self.db.execute(
            select(Author, counts.c.book_count)
            .outerjoin(counts, Author.id == counts.c.author_id)
            .where(Author.id == author_id)
        ).first()

    def list(self, q: str | None, offset: int, limit: int) -> list[AuthorCountRow]:
        counts = self._book_count_subquery()
        stmt = (
            select(Author, counts.c.book_count)
            .outerjoin(counts, Author.id == counts.c.author_id)
            .where(*self._filters(q))
            .order_by(Author.name, Author.id)
            .offset(offset)
            .limit(limit)
        )
        return list(self.db.execute(stmt).all())

    def count(self, q: str | None) -> int:
        return self.db.scalar(
            select(func.count()).select_from(select(Author.id).where(*self._filters(q)).subquery())
        )

    def book_count(self, author_id: int) -> int:
        return self.db.scalar(
            select(func.count())
            .select_from(book_authors)
            .where(book_authors.c.author_id == author_id)
        )

    def add(self, author: Author) -> None:
        self.db.add(author)

    def delete(self, author: Author) -> None:
        self.db.delete(author)

    @staticmethod
    def _filters(q: str | None) -> list:
        return [Author.name.ilike(f"%{q}%")] if q else []

    @staticmethod
    def _book_count_subquery():
        return (
            select(
                book_authors.c.author_id.label("author_id"),
                func.count(book_authors.c.book_id).label("book_count"),
            )
            .group_by(book_authors.c.author_id)
            .subquery()
        )
