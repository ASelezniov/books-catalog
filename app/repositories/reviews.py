from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.review import Review


class ReviewRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, review_id: int) -> Review | None:
        return self.db.get(Review, review_id)

    def list_by_book(self, book_id: int, offset: int, limit: int) -> list[Review]:
        return list(
            self.db.scalars(
                select(Review)
                .where(Review.book_id == book_id)
                .order_by(Review.created_at.desc(), Review.id.desc())
                .offset(offset)
                .limit(limit)
            ).all()
        )

    def count_by_book(self, book_id: int) -> int:
        return self.db.scalar(select(func.count(Review.id)).where(Review.book_id == book_id))

    def add(self, review: Review) -> None:
        self.db.add(review)

    def delete(self, review: Review) -> None:
        self.db.delete(review)
