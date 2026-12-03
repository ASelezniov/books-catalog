from __future__ import annotations

import logging

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import ConflictError, NotFoundError
from app.models.author import Author
from app.repositories.authors import AuthorRepository
from app.schemas.author import AuthorCreate, AuthorRead, AuthorUpdate
from app.schemas.common import Page

logger = logging.getLogger(__name__)


class AuthorService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = AuthorRepository(db)

    def list(self, q: str | None, page: int, size: int) -> Page[AuthorRead]:
        total = self.repo.count(q)
        rows = self.repo.list(q, offset=(page - 1) * size, limit=size)
        items = [self._to_read(author, book_count) for author, book_count in rows]
        return Page(
            items=items, total=total, page=page, size=size, pages=(total + size - 1) // size
        )

    def get(self, author_id: int) -> AuthorRead:
        row = self.repo.get_with_book_count(author_id)
        if row is None:
            raise NotFoundError("Автор не найден")
        return self._to_read(*row)

    def create(self, payload: AuthorCreate) -> AuthorRead:
        author = Author(name=payload.name, bio=payload.bio)
        self.repo.add(author)
        try:
            self.db.commit()
        except IntegrityError as err:
            self.db.rollback()
            raise ConflictError("Автор с таким именем уже существует") from err
        logger.info("Автор создан: id=%s name=%r", author.id, author.name)
        return self._to_read(author, 0)

    def update(self, author_id: int, payload: AuthorUpdate) -> AuthorRead:
        author = self.repo.get(author_id)
        if author is None:
            raise NotFoundError("Автор не найден")
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(author, field, value)
        try:
            self.db.commit()
        except IntegrityError as err:
            self.db.rollback()
            raise ConflictError("Автор с таким именем уже существует") from err
        logger.info("Автор обновлён: id=%s", author_id)
        return self.get(author_id)

    def delete(self, author_id: int) -> None:
        author = self.repo.get(author_id)
        if author is None:
            raise NotFoundError("Автор не найден")
        if self.repo.book_count(author_id):
            raise ConflictError("Нельзя удалить автора: у него есть книги в каталоге")
        self.repo.delete(author)
        self.db.commit()
        logger.info("Автор удалён: id=%s", author_id)

    @staticmethod
    def _to_read(author: Author, book_count) -> AuthorRead:
        return AuthorRead(
            id=author.id, name=author.name, bio=author.bio, book_count=book_count or 0
        )
