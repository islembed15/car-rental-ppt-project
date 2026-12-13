"""Database connection setup: engine, session factory and the declarative Base.

The connection string is read from the ``DATABASE_URL`` variable in ``.env`` so
that passwords never appear in the source code.
"""

import os
from collections.abc import Iterator

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Copy .env.example to .env and fill in your "
        "PostgreSQL connection string."
    )

# SQLite (handy for quick local demos) refuses connections shared between
# threads unless told otherwise; FastAPI serves requests from a thread pool.
_connect_args = (
    {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
)

engine = create_engine(DATABASE_URL, connect_args=_connect_args)
# expire_on_commit=False keeps objects readable after commit (e.g. to build an
# API response) without an extra round trip to the database.
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Parent class of every SQLAlchemy model in the project."""


def get_session() -> Iterator[Session]:
    """Yield a database session and always close it afterwards.

    FastAPI uses this as a dependency (``Depends(get_session)``), so every
    request gets its own session that is closed even if the request fails.
    """
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
