from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.exceptions import NotFoundError
from app.models.review import Review
from app.repositories.books import BookRepository
from app.repositories.reviews import ReviewRepository
from app.schemas.common import Page
from app.schemas.review import ReviewCreate, ReviewRead, ReviewUpdate

logger = logging.getLogger(__name__)


class ReviewService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ReviewRepository(db)
        self.books = BookRepository(db)

    def list(self, book_id: int, page: int, size: int) -> Page[ReviewRead]:
        self._ensure_book(book_id)
        total = self.repo.count_by_book(book_id)
        reviews = self.repo.list_by_book(book_id, offset=(page - 1) * size, limit=size)
        return Page(
            items=[ReviewRead.model_validate(r) for r in reviews],
            total=total,
            page=page,
            size=size,
            pages=(total + size - 1) // size,
        )

    def create(self, book_id: int, payload: ReviewCreate) -> ReviewRead:
        self._ensure_book(book_id)
        review = Review(
            book_id=book_id,
            reviewer_name=payload.reviewer_name,
            rating=payload.rating,
            text=payload.text,
        )
        self.repo.add(review)
        self.db.commit()
        self.db.refresh(review)
        logger.info(
            "Рецензия создана: id=%s book_id=%s rating=%s", review.id, book_id, review.rating
        )
        return ReviewRead.model_validate(review)

    def update(self, review_id: int, payload: ReviewUpdate) -> ReviewRead:
        review = self._get(review_id)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(review, field, value)
        self.db.commit()
        self.db.refresh(review)
        logger.info("Рецензия обновлена: id=%s", review_id)
        return ReviewRead.model_validate(review)

    def delete(self, review_id: int) -> None:
        review = self._get(review_id)
        self.repo.delete(review)
        self.db.commit()
        logger.info("Рецензия удалена: id=%s", review_id)

    def _get(self, review_id: int) -> Review:
        review = self.repo.get(review_id)
        if review is None:
            raise NotFoundError("Рецензия не найдена")
        return review

    def _ensure_book(self, book_id: int) -> None:
        if self.books.get(book_id) is None:
            raise NotFoundError("Книга не найдена")
