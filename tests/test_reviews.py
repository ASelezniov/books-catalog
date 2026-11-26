def _add_review(client, book_id, rating=5, name="Читатель", text="Отличная книга"):
    return client.post(
        f"/api/books/{book_id}/reviews",
        json={"reviewer_name": name, "rating": rating, "text": text},
    )


def test_create_review_updates_rating(client, book):
    response = _add_review(client, book["id"], rating=4)
    assert response.status_code == 201
    data = response.json()
    assert data["rating"] == 4
    assert data["book_id"] == book["id"]

    book_data = client.get(f"/api/books/{book['id']}").json()
    assert book_data["avg_rating"] == 4.0
    assert book_data["review_count"] == 1


def test_review_rating_out_of_range(client, book):
    assert _add_review(client, book["id"], rating=0).status_code == 422
    assert _add_review(client, book["id"], rating=6).status_code == 422


def test_review_empty_text(client, book):
    assert _add_review(client, book["id"], text="").status_code == 422


def test_review_missing_book(client):
    assert _add_review(client, 999999).status_code == 404
    assert client.get("/api/books/999999/reviews").status_code == 404


def test_list_reviews_newest_first(client, book):
    ids = [_add_review(client, book["id"], text=f"Рецензия {i}").json()["id"] for i in range(3)]
    data = client.get(f"/api/books/{book['id']}/reviews").json()
    assert data["total"] == 3
    assert [r["id"] for r in data["items"]] == list(reversed(ids))


def test_list_reviews_pagination(client, book):
    for i in range(5):
        _add_review(client, book["id"], text=f"Рецензия {i}")
    data = client.get(f"/api/books/{book['id']}/reviews", params={"page": 2, "size": 2}).json()
    assert data["total"] == 5
    assert data["pages"] == 3
    assert len(data["items"]) == 2


def test_average_rating_multiple_reviews(client, book):
    _add_review(client, book["id"], rating=4)
    _add_review(client, book["id"], rating=5)
    data = client.get(f"/api/books/{book['id']}").json()
    assert data["avg_rating"] == 4.5
    assert data["review_count"] == 2


def test_patch_review(client, book):
    review = _add_review(client, book["id"], rating=3).json()
    response = client.patch(f"/api/reviews/{review['id']}", json={"rating": 5, "text": "Перечитал"})
    assert response.status_code == 200
    assert response.json()["rating"] == 5
    assert client.get(f"/api/books/{book['id']}").json()["avg_rating"] == 5.0


def test_patch_missing_review(client):
    assert client.patch("/api/reviews/999999", json={"rating": 5}).status_code == 404


def test_delete_review(client, book):
    review = _add_review(client, book["id"]).json()
    assert client.delete(f"/api/reviews/{review['id']}").status_code == 204
    assert client.patch(f"/api/reviews/{review['id']}", json={"rating": 5}).status_code == 404
    assert client.get(f"/api/books/{book['id']}").json()["review_count"] == 0
