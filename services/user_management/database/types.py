"""
Database type compatibility for different backends.
"""

from uuid import UUID

from sqlalchemy import JSON, String
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.types import CHAR, TypeDecorator


class JSONB_OR_JSON(TypeDecorator):
    """
    JSONB type that falls back to JSON for non-PostgreSQL databases.
    """

    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB())
        else:
            return dialect.type_descriptor(JSON())


class INET_OR_STRING(TypeDecorator):
    """
    INET type that falls back to String for non-PostgreSQL databases.
    """

    impl = String(50)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(INET())
        else:
            return dialect.type_descriptor(String(50))


class UUID_OR_STRING(TypeDecorator):
    """
    UUID type that falls back to String for non-PostgreSQL databases.
    Automatically converts UUID objects to/from strings for SQLite.
    """

    impl = CHAR(36)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PostgresUUID(as_uuid=True))
        else:
            return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):
        """Convert UUID to string for non-PostgreSQL databases."""
        if value is None:
            return value
        if dialect.name == "postgresql":
            return value
        else:
            if isinstance(value, UUID):
                return str(value)
            return value

    def process_result_value(self, value, dialect):
        """Convert string back to UUID for non-PostgreSQL databases."""
        if value is None:
            return value
        if dialect.name == "postgresql":
            return value
        else:
            if isinstance(value, str):
                return UUID(value)
            return value
