"""merge auth and validation migration heads

Revision ID: 9f6b2c1d4e80
Revises: 67766238c47b, 4a2d9e8f1c10
"""
from typing import Sequence, Union


revision: str = "9f6b2c1d4e80"
down_revision: Union[str, Sequence[str], None] = ("67766238c47b", "4a2d9e8f1c10")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
