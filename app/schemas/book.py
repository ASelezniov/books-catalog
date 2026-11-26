from pydantic import BaseModel, ConfigDict, Field

from app.schemas.author import AuthorRead


class BookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    publication_year: int = Field(ge=1450, le=2100)
    isbn: str | None = Field(default=None, max_length=20)
    description: str | None = None
    author_ids: list[int] = Field(min_length=1)


class BookUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    publication_year: int | None = Field(default=None, ge=1450, le=2100)
    isbn: str | None = Field(default=None, max_length=20)
    description: str | None = None
    author_ids: list[int] | None = Field(default=None, min_length=1)


class BookRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    publication_year: int
    isbn: str | None
    description: str | None
    authors: list[AuthorRead]
    avg_rating: float | None
    review_count: int
