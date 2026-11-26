from typing import Annotated

from fastapi import APIRouter, Query, status

from app.deps import BookServiceDep
from app.schemas.book import BookCreate, BookRead, BookUpdate
from app.schemas.common import Page

router = APIRouter(prefix="/api/books", tags=["books"])


@router.get("", response_model=Page[BookRead])
def list_books(
    service: BookServiceDep,
    q: str | None = None,
    author_id: int | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    sort: Annotated[str, Query(pattern="^(-?title|-?year|-?rating)$")] = "title",
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 12,
):
    return service.list(
        q=q,
        author_id=author_id,
        year_from=year_from,
        year_to=year_to,
        sort=sort,
        page=page,
        size=size,
    )


@router.get("/{book_id}", response_model=BookRead)
def get_book(book_id: int, service: BookServiceDep):
    return service.get(book_id)


@router.post("", response_model=BookRead, status_code=status.HTTP_201_CREATED)
def create_book(payload: BookCreate, service: BookServiceDep):
    return service.create(payload)


@router.patch("/{book_id}", response_model=BookRead)
def update_book(book_id: int, payload: BookUpdate, service: BookServiceDep):
    return service.update(book_id, payload)


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(book_id: int, service: BookServiceDep):
    service.delete(book_id)
