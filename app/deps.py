from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.authors import AuthorService
from app.services.books import BookService
from app.services.reviews import ReviewService

DbSession = Annotated[Session, Depends(get_db)]


def get_author_service(db: DbSession) -> AuthorService:
    return AuthorService(db)


def get_book_service(db: DbSession) -> BookService:
    return BookService(db)


def get_review_service(db: DbSession) -> ReviewService:
    return ReviewService(db)


AuthorServiceDep = Annotated[AuthorService, Depends(get_author_service)]
BookServiceDep = Annotated[BookService, Depends(get_book_service)]
ReviewServiceDep = Annotated[ReviewService, Depends(get_review_service)]
