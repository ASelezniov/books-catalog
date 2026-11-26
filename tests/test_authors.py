def test_create_author(client):
    response = client.post("/api/authors", json={"name": "Новый автор", "bio": "Биография"})
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Новый автор"
    assert data["book_count"] == 0


def test_create_duplicate_author(client, author):
    response = client.post("/api/authors", json={"name": author["name"]})
    assert response.status_code == 409


def test_get_author(client, author):
    response = client.get(f"/api/authors/{author['id']}")
    assert response.status_code == 200
    assert response.json()["name"] == author["name"]


def test_get_missing_author(client):
    assert client.get("/api/authors/999999").status_code == 404


def test_list_authors_search_and_book_count(client, author, book):
    client.post("/api/authors", json={"name": "Совершенно другой"})
    data = client.get("/api/authors", params={"q": "тестовый"}).json()
    assert data["total"] == 1
    assert data["items"][0]["book_count"] == 1


def test_patch_author(client, author):
    response = client.patch(f"/api/authors/{author['id']}", json={"name": "Переименованный"})
    assert response.status_code == 200
    assert response.json()["name"] == "Переименованный"


def test_delete_author_without_books(client, author):
    assert client.delete(f"/api/authors/{author['id']}").status_code == 204
    assert client.get(f"/api/authors/{author['id']}").status_code == 404


def test_delete_author_with_books_conflict(client, author, book):
    response = client.delete(f"/api/authors/{author['id']}")
    assert response.status_code == 409
    assert client.get(f"/api/authors/{author['id']}").status_code == 200
