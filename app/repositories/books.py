from __future__ import annotations

from sqlalchemy import Row, func, select
from sqlalchemy.orm import Session, selectinload

from app.models.author import Author
from app.models.book import Book
from app.models.review import Review

BookRatingRow = Row[tuple[Book, float | None, int | None]]


class BookRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, book_id: int) -> Book | None:
        return self.db.get(Book, book_id)

    def get_with_rating(self, book_id: int) -> BookRatingRow | None:
        ratings = self._rating_subquery()
        return self.db.execute(
            select(Book, ratings.c.avg_rating, ratings.c.review_count)
            .outerjoin(ratings, Book.id == ratings.c.book_id)
            .where(Book.id == book_id)
            .options(selectinload(Book.authors))
        ).first()

    def list(
        self,
        *,
        q: str | None,
        author_id: int | None,
        year_from: int | None,
        year_to: int | None,
        sort: str,
        offset: int,
        limit: int,
    ) -> list[BookRatingRow]:
        ratings = self._rating_subquery()
        stmt = (
            select(Book, ratings.c.avg_rating, ratings.c.review_count)
            .outerjoin(ratings, Book.id == ratings.c.book_id)
            .where(*self._filters(q, author_id, year_from, year_to))
            .options(selectinload(Book.authors))
            .order_by(self._sort_clause(sort, ratings), Book.id)
            .offset(offset)
            .limit(limit)
        )
        return list(self.db.execute(stmt).all())

    def count(
        self,
        *,
        q: str | None,
        author_id: int | None,
        year_from: int | None,
        year_to: int | None,
    ) -> int:
        return self.db.scalar(
            select(func.count()).select_from(
                select(Book.id).where(*self._filters(q, author_id, year_from, year_to)).subquery()
            )
        )

    def add(self, book: Book) -> None:
        self.db.add(book)

    def delete(self, book: Book) -> None:
        self.db.delete(book)

    @staticmethod
    def _filters(
        q: str | None, author_id: int | None, year_from: int | None, year_to: int | None
    ) -> list:
        filters = []
        if q:
            filters.append(Book.title.ilike(f"%{q}%"))
        if author_id is not None:
            filters.append(Book.authors.any(Author.id == author_id))
        if year_from is not None:
            filters.append(Book.publication_year >= year_from)
        if year_to is not None:
            filters.append(Book.publication_year <= year_to)
        return filters

    @staticmethod
    def _sort_clause(sort: str, ratings):
        sort_map = {
            "title": Book.title.asc(),
            "-title": Book.title.desc(),
            "year": Book.publication_year.asc(),
            "-year": Book.publication_year.desc(),
            "rating": ratings.c.avg_rating.asc().nulls_last(),
            "-rating": ratings.c.avg_rating.desc().nulls_last(),
        }
        return sort_map[sort]

    @staticmethod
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
