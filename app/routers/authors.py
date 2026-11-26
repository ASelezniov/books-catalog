from typing import Annotated

from fastapi import APIRouter, Query, status

from app.deps import AuthorServiceDep
from app.schemas.author import AuthorCreate, AuthorRead, AuthorUpdate
from app.schemas.common import Page

router = APIRouter(prefix="/api/authors", tags=["authors"])


@router.get("", response_model=Page[AuthorRead])
def list_authors(
    service: AuthorServiceDep,
    q: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
):
    return service.list(q=q, page=page, size=size)


@router.get("/{author_id}", response_model=AuthorRead)
def get_author(author_id: int, service: AuthorServiceDep):
    return service.get(author_id)


@router.post("", response_model=AuthorRead, status_code=status.HTTP_201_CREATED)
def create_author(payload: AuthorCreate, service: AuthorServiceDep):
    return service.create(payload)


@router.patch("/{author_id}", response_model=AuthorRead)
def update_author(author_id: int, payload: AuthorUpdate, service: AuthorServiceDep):
    return service.update(author_id, payload)


@router.delete("/{author_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_author(author_id: int, service: AuthorServiceDep):
    service.delete(author_id)
