import os

from app.db.models import Base
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

DATABASE_PATH = os.getenv("MENTORING_DB", "mentoring.db")

# One engine for the whole process; SQLite stores everything in a single file.
engine = create_engine(f"sqlite:///{DATABASE_PATH}")

# expire_on_commit=False keeps returned objects readable after the session closes.
SessionLocal = sessionmaker(engine, expire_on_commit=False)


@event.listens_for(engine, "connect")
def _fk_on(dbapi_conn, _record):
    """SQLite does not support foreign_keys by default. We enable FKs on every session connect."""
    dbapi_conn.execute("PRAGMA foreign_keys = ON")  # pyright: ignore[reportUnknownMemberType]


def init_db() -> None:
    # Create any missing tables without touching existing rows.
    Base.metadata.create_all(engine)
