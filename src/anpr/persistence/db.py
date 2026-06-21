"""SQLAlchemy engine/session management for the local SQLite store."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator, Optional

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


_engine: Optional[Engine] = None
_SessionFactory: Optional[sessionmaker[Session]] = None


def init_engine(database_url: str, *, echo: bool = False, create_all: bool = False) -> Engine:
    """Initialise the process-wide engine + session factory.

    `create_all=True` is convenient for tests / the walking skeleton; production
    schema is owned by Alembic migrations.
    """
    global _engine, _SessionFactory
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    _engine = create_engine(database_url, echo=echo, future=True, connect_args=connect_args)
    _SessionFactory = sessionmaker(bind=_engine, expire_on_commit=False, future=True)
    if create_all:
        # Import models so they register on Base.metadata before create_all.
        from . import models  # noqa: F401

        Base.metadata.create_all(_engine)
    return _engine


def get_session() -> Session:
    if _SessionFactory is None:
        raise RuntimeError("Engine not initialised — call init_engine() first")
    return _SessionFactory()


@contextmanager
def session_scope() -> Iterator[Session]:
    """Transactional session scope: commit on success, rollback on error."""
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
