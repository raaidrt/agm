"""SQLAlchemy base configuration and session factory."""

from pathlib import Path
from typing import TYPE_CHECKING

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

if TYPE_CHECKING:
    from sqlalchemy.orm import sessionmaker as SessionMaker


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""

    pass


def get_db_path(repo_root: Path | None = None) -> Path:
    """Get the database path within the git repository.

    Args:
        repo_root: Root of the git repository. Defaults to current directory.

    Returns:
        Path to the SQLite database file.
    """
    if repo_root is None:
        repo_root = Path.cwd()
    return repo_root / ".git" / "agm" / "agm.db"


def create_session_factory(db_path: Path | None = None) -> "sessionmaker[Session]":
    """Create a session factory for database operations.

    Args:
        db_path: Path to the SQLite database. If None, uses default location.

    Returns:
        A sessionmaker instance configured for the database.
    """
    if db_path is None:
        db_path = get_db_path()

    # Ensure the directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    engine = create_engine(f"sqlite:///{db_path}", echo=False)

    # Import models to ensure they're registered with Base
    from agm.models import agent  # noqa: F401

    # Create all tables
    Base.metadata.create_all(engine)

    return sessionmaker(bind=engine)
