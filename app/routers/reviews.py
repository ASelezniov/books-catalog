from typing import Annotated

from fastapi import APIRouter, Query, status

from app.deps import ReviewServiceDep
from app.schemas.common import Page
from app.schemas.review import ReviewCreate, ReviewRead, ReviewUpdate

router = APIRouter(tags=["reviews"])


@router.get("/api/books/{book_id}/reviews", response_model=Page[ReviewRead])
def list_reviews(
    book_id: int,
    service: ReviewServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 10,
):
    return service.list(book_id, page=page, size=size)


@router.post(
    "/api/books/{book_id}/reviews",
    response_model=ReviewRead,
    status_code=status.HTTP_201_CREATED,
)
def create_review(book_id: int, payload: ReviewCreate, service: ReviewServiceDep):
    return service.create(book_id, payload)


@router.patch("/api/reviews/{review_id}", response_model=ReviewRead)
def update_review(review_id: int, payload: ReviewUpdate, service: ReviewServiceDep):
    return service.update(review_id, payload)


@router.delete("/api/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(review_id: int, service: ReviewServiceDep):
    service.delete(review_id)
