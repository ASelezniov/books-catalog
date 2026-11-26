from sqlalchemy import func, select

from app.models.review import Review


def test_create_book(client, author):
    response = client.post(
        "/api/books",
        json={
            "title": "Новая книга",
            "publication_year": 2021,
            "isbn": "978-5-00-000002-7",
            "description": "Описание",
            "author_ids": [author["id"]],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Новая книга"
    assert data["publication_year"] == 2021
    assert data["authors"][0]["id"] == author["id"]
    assert data["avg_rating"] is None
    assert data["review_count"] == 0


def test_create_book_unknown_author(client):
    response = client.post(
        "/api/books",
        json={"title": "Книга", "publication_year": 2000, "author_ids": [999999]},
    )
    assert response.status_code == 422


def test_create_book_empty_authors(client):
    response = client.post(
        "/api/books", json={"title": "Книга", "publication_year": 2000, "author_ids": []}
    )
    assert response.status_code == 422


def test_create_book_invalid_year(client, author):
    response = client.post(
        "/api/books",
        json={"title": "Книга", "publication_year": 1200, "author_ids": [author["id"]]},
    )
    assert response.status_code == 422


def test_create_book_duplicate_isbn(client, book):
    response = client.post(
        "/api/books",
        json={
            "title": "Другая книга",
            "publication_year": 2005,
            "isbn": book["isbn"],
            "author_ids": [book["authors"][0]["id"]],
        },
    )
    assert response.status_code == 409


def test_get_book(client, book):
    response = client.get(f"/api/books/{book['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == book["id"]


def test_get_missing_book(client):
    assert client.get("/api/books/999999").status_code == 404


def test_list_pagination(client, author):
    for i in range(5):
        client.post(
            "/api/books",
            json={
                "title": f"Книга {i}",
                "publication_year": 2000 + i,
                "author_ids": [author["id"]],
            },
        )
    response = client.get("/api/books", params={"page": 2, "size": 2})
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 5
    assert data["pages"] == 3
    assert data["page"] == 2
    assert len(data["items"]) == 2


def test_list_search(client, author):
    for title in ("Война и мир", "Анна Каренина"):
        client.post(
            "/api/books",
            json={"title": title, "publication_year": 1870, "author_ids": [author["id"]]},
        )
    data = client.get("/api/books", params={"q": "война"}).json()
    assert data["total"] == 1
    assert data["items"][0]["title"] == "Война и мир"


def test_list_filter_by_author(client, author):
    other = client.post("/api/authors", json={"name": "Другой автор"}).json()
    client.post(
        "/api/books",
        json={"title": "Книга А", "publication_year": 2000, "author_ids": [author["id"]]},
    )
    client.post(
        "/api/books",
        json={"title": "Книга Б", "publication_year": 2001, "author_ids": [other["id"]]},
    )
    data = client.get("/api/books", params={"author_id": other["id"]}).json()
    assert data["total"] == 1
    assert data["items"][0]["title"] == "Книга Б"


def test_list_filter_by_year(client, author):
    for year in (1990, 2000, 2010):
        client.post(
            "/api/books",
            json={"title": f"Книга {year}", "publication_year": year, "author_ids": [author["id"]]},
        )
    data = client.get("/api/books", params={"year_from": 1995, "year_to": 2005}).json()
    assert data["total"] == 1
    assert data["items"][0]["publication_year"] == 2000


def test_list_sort_by_rating(client, author):
    low = client.post(
        "/api/books",
        json={"title": "Низкий рейтинг", "publication_year": 2000, "author_ids": [author["id"]]},
    ).json()
    high = client.post(
        "/api/books",
        json={"title": "Высокий рейтинг", "publication_year": 2001, "author_ids": [author["id"]]},
    ).json()
    client.post(
        f"/api/books/{low['id']}/reviews",
        json={"reviewer_name": "Читатель", "rating": 2, "text": "Слабо"},
    )
    client.post(
        f"/api/books/{high['id']}/reviews",
        json={"reviewer_name": "Читатель", "rating": 5, "text": "Отлично"},
    )
    data = client.get("/api/books", params={"sort": "-rating"}).json()
    assert data["items"][0]["id"] == high["id"]


def test_patch_book(client, book):
    response = client.patch(
        f"/api/books/{book['id']}", json={"title": "Обновлённое название", "publication_year": 2010}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Обновлённое название"
    assert data["publication_year"] == 2010
    assert data["isbn"] == book["isbn"]


def test_patch_book_replace_authors(client, book):
    other = client.post("/api/authors", json={"name": "Новый автор"}).json()
    response = client.patch(f"/api/books/{book['id']}", json={"author_ids": [other["id"]]})
    assert response.status_code == 200
    assert [a["id"] for a in response.json()["authors"]] == [other["id"]]


def test_patch_missing_book(client):
    assert client.patch("/api/books/999999", json={"title": "X"}).status_code == 404


def test_delete_book(client, book):
    assert client.delete(f"/api/books/{book['id']}").status_code == 204
    assert client.get(f"/api/books/{book['id']}").status_code == 404


def test_delete_book_cascades_reviews(client, book, db):
    client.post(
        f"/api/books/{book['id']}/reviews",
        json={"reviewer_name": "Читатель", "rating": 5, "text": "Хорошо"},
    )
    assert client.delete(f"/api/books/{book['id']}").status_code == 204
    assert db.scalar(select(func.count(Review.id))) == 0
