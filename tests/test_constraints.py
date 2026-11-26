"""Проверка ограничений предметной области на уровне самой БД (в обход API)."""

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from app.models.review import Review


def test_db_check_review_rating(db, book):
    with pytest.raises(IntegrityError):
        db.execute(
            text(
                "INSERT INTO reviews (book_id, reviewer_name, rating, text) "
                "VALUES (:book_id, 'Хакер', 6, 'Обход CHECK')"
            ),
            {"book_id": book["id"]},
        )
    db.rollback()


def test_db_check_book_year(db):
    with pytest.raises(IntegrityError):
        db.execute(text("INSERT INTO books (title, publication_year) VALUES ('Летопись', 1000)"))
    db.rollback()


def test_db_unique_isbn(db, book):
    with pytest.raises(IntegrityError):
        db.execute(
            text(
                "INSERT INTO books (title, publication_year, isbn) VALUES ('Дубликат', 2000, :isbn)"
            ),
            {"isbn": book["isbn"]},
        )
    db.rollback()


def test_db_unique_author_name(db, author):
    with pytest.raises(IntegrityError):
        db.execute(text("INSERT INTO authors (name) VALUES (:name)"), {"name": author["name"]})
    db.rollback()


def test_db_review_foreign_key(db):
    with pytest.raises(IntegrityError):
        db.execute(
            text(
                "INSERT INTO reviews (book_id, reviewer_name, rating, text) "
                "VALUES (999999, 'Призрак', 5, 'Несуществующая книга')"
            )
        )
    db.rollback()


def test_db_author_delete_restrict(db, author, book):
    with pytest.raises(IntegrityError):
        db.execute(text("DELETE FROM authors WHERE id = :id"), {"id": author["id"]})
    db.rollback()


def test_db_book_delete_cascades_reviews(db, book, client):
    client.post(
        f"/api/books/{book['id']}/reviews",
        json={"reviewer_name": "Читатель", "rating": 5, "text": "Хорошо"},
    )
    db.execute(text("DELETE FROM books WHERE id = :id"), {"id": book["id"]})
    assert db.scalar(select(func.count(Review.id))) == 0


def test_db_not_null_title(db):
    with pytest.raises(IntegrityError):
        db.execute(text("INSERT INTO books (title, publication_year) VALUES (NULL, 2000)"))
    db.rollback()
