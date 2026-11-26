"""Тесты сервисного слоя напрямую (без HTTP): бизнес-правила и доменные ошибки."""

import pytest

from app.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.schemas.author import AuthorCreate, AuthorUpdate
from app.schemas.book import BookCreate, BookUpdate
from app.schemas.review import ReviewCreate, ReviewUpdate
from app.services.authors import AuthorService
from app.services.books import BookService
from app.services.reviews import ReviewService


def test_author_service_crud(db):
    service = AuthorService(db)
    created = service.create(AuthorCreate(name="Сервисный автор", bio="Биография"))
    assert created.book_count == 0
    assert service.get(created.id).name == "Сервисный автор"

    updated = service.update(created.id, AuthorUpdate(name="Переименованный"))
    assert updated.name == "Переименованный"

    service.delete(created.id)
    with pytest.raises(NotFoundError):
        service.get(created.id)


def test_author_service_duplicate_conflict(db):
    service = AuthorService(db)
    service.create(AuthorCreate(name="Дубликат"))
    with pytest.raises(ConflictError):
        service.create(AuthorCreate(name="Дубликат"))


def test_author_service_delete_with_books_conflict(db):
    author = AuthorService(db).create(AuthorCreate(name="Автор с книгой"))
    BookService(db).create(BookCreate(title="Книга", publication_year=2000, author_ids=[author.id]))
    with pytest.raises(ConflictError):
        AuthorService(db).delete(author.id)


def test_book_service_unknown_author(db):
    with pytest.raises(BusinessRuleError):
        BookService(db).create(
            BookCreate(title="Книга", publication_year=2000, author_ids=[999999])
        )


def test_book_service_duplicate_isbn_conflict(db):
    author = AuthorService(db).create(AuthorCreate(name="Автор"))
    service = BookService(db)
    service.create(
        BookCreate(
            title="Книга 1", publication_year=2000, isbn="978-5-00-000099-7", author_ids=[author.id]
        )
    )
    with pytest.raises(ConflictError):
        service.create(
            BookCreate(
                title="Книга 2",
                publication_year=2001,
                isbn="978-5-00-000099-7",
                author_ids=[author.id],
            )
        )


def test_book_service_update_and_rating(db):
    author = AuthorService(db).create(AuthorCreate(name="Автор"))
    service = BookService(db)
    book = service.create(BookCreate(title="Книга", publication_year=2000, author_ids=[author.id]))
    assert book.avg_rating is None

    ReviewService(db).create(
        book.id, ReviewCreate(reviewer_name="Читатель", rating=4, text="Хорошо")
    )
    ReviewService(db).create(
        book.id, ReviewCreate(reviewer_name="Читатель 2", rating=5, text="Отлично")
    )
    assert service.get(book.id).avg_rating == 4.5

    updated = service.update(book.id, BookUpdate(title="Новое название"))
    assert updated.title == "Новое название"
    assert updated.review_count == 2


def test_review_service_missing_book(db):
    service = ReviewService(db)
    with pytest.raises(NotFoundError):
        service.create(999999, ReviewCreate(reviewer_name="Призрак", rating=5, text="Текст"))
    with pytest.raises(NotFoundError):
        service.list(999999, page=1, size=10)


def test_review_service_update_delete(db):
    author = AuthorService(db).create(AuthorCreate(name="Автор"))
    book = BookService(db).create(
        BookCreate(title="Книга", publication_year=2000, author_ids=[author.id])
    )
    service = ReviewService(db)
    review = service.create(
        book.id, ReviewCreate(reviewer_name="Читатель", rating=3, text="Нормально")
    )
    assert service.update(review.id, ReviewUpdate(rating=5)).rating == 5

    service.delete(review.id)
    with pytest.raises(NotFoundError):
        service.update(review.id, ReviewUpdate(rating=1))


def test_book_service_delete_cascades_reviews(db):
    author = AuthorService(db).create(AuthorCreate(name="Автор"))
    books = BookService(db)
    book = books.create(BookCreate(title="Книга", publication_year=2000, author_ids=[author.id]))
    reviews = ReviewService(db)
    reviews.create(book.id, ReviewCreate(reviewer_name="Читатель", rating=5, text="Отлично"))

    books.delete(book.id)
    with pytest.raises(NotFoundError):
        reviews.list(book.id, page=1, size=10)
