"""SQLAlchemy declarative base and common model utilities.

This module provides the declarative base class used by all ORM models in the
application, along with reusable mixins for cross-cutting concerns such as
timestamp tracking. All models should inherit from :class:`Base` so that they
are registered with the shared metadata and picked up by Alembic migrations.
"""

from __future__ import annotations

import re
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column

_CAMEL_TO_SNAKE_FIRST = re.compile(r"(.)([A-Z][a-z]+)")
_CAMEL_TO_SNAKE_ALL = re.compile(r"([a-z0-9])([A-Z])")


def _camel_to_snake(name: str) -> str:
    """Convert a CamelCase class name to snake_case for use as a table name."""
    intermediate = _CAMEL_TO_SNAKE_FIRST.sub(r"\1_\2", name)
    return _CAMEL_TO_SNAKE_ALL.sub(r"\1_\2", intermediate).lower()


class Base(DeclarativeBase):
    """Declarative base class shared by all ORM models.

    Provides automatic ``__tablename__`` generation derived from the class name
    (converted to snake_case). Subclasses may override ``__tablename__`` when a
    custom name is required.
    """

    @declared_attr.directive
    def __tablename__(cls) -> str:  # noqa: N805
        return _camel_to_snake(cls.__name__)


class TimestampMixin:
    """Mixin adding ``created_at`` and ``updated_at`` timezone-aware timestamps.

    The columns default to the database's current time on insert, and
    ``updated_at`` is automatically refreshed on update via ``onupdate``.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
