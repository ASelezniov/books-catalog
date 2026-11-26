"""ISBN и индексы под запросы каталога (поиск, фильтры, рейтинги).

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-24

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("books", sa.Column("isbn", sa.String(length=20), nullable=True))
    op.create_unique_constraint("uq_books_isbn", "books", ["isbn"])
    op.create_index("ix_books_publication_year", "books", ["publication_year"])
    op.create_index("ix_reviews_book_id", "reviews", ["book_id"])


def downgrade() -> None:
    op.drop_index("ix_reviews_book_id", table_name="reviews")
    op.drop_index("ix_books_publication_year", table_name="books")
    op.drop_constraint("uq_books_isbn", "books", type_="unique")
    op.drop_column("books", "isbn")
