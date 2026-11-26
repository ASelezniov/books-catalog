from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.deps import DbSession
from app.models.book import Book
from app.models.review import Review
from app.schemas.common import Page
from app.schemas.review import ReviewCreate, ReviewRead, ReviewUpdate

router = APIRouter(tags=["reviews"])


def _ensure_book(db: DbSession, book_id: int) -> None:
    if db.get(Book, book_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Книга не найдена")


@router.get("/api/books/{book_id}/reviews", response_model=Page[ReviewRead])
def list_reviews(
    book_id: int,
    db: DbSession,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 10,
):
    _ensure_book(db, book_id)
    total = db.scalar(select(func.count(Review.id)).where(Review.book_id == book_id))
    items = db.scalars(
        select(Review)
        .where(Review.book_id == book_id)
        .order_by(Review.created_at.desc(), Review.id.desc())
        .offset((page - 1) * size)
        .limit(size)
    ).all()
    return Page(
        items=[ReviewRead.model_validate(r) for r in items],
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size,
    )


@router.post(
    "/api/books/{book_id}/reviews",
    response_model=ReviewRead,
    status_code=status.HTTP_201_CREATED,
)
def create_review(book_id: int, payload: ReviewCreate, db: DbSession):
    _ensure_book(db, book_id)
    review = Review(
        book_id=book_id,
        reviewer_name=payload.reviewer_name,
        rating=payload.rating,
        text=payload.text,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return ReviewRead.model_validate(review)


@router.patch("/api/reviews/{review_id}", response_model=ReviewRead)
def update_review(review_id: int, payload: ReviewUpdate, db: DbSession):
    review = db.get(Review, review_id)
    if review is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Рецензия не найдена")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(review, field, value)
    db.commit()
    db.refresh(review)
    return ReviewRead.model_validate(review)


@router.delete("/api/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(review_id: int, db: DbSession):
    review = db.get(Review, review_id)
    if review is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Рецензия не найдена")
    db.delete(review)
    db.commit()
