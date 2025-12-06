import os
import uuid
from typing import Generator

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String, create_engine
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

# --- Lazy engine and sessionmaker singletons (no side effects at import time) ---
_engine = None
_SessionLocal = None


def _db_url() -> str:
    # TEST_DATABASE_URL (set by tests) takes precedence.
    return (
        os.environ.get("TEST_DATABASE_URL")
        or os.environ.get("DATABASE_URL")
        or "sqlite:///./dev.db"
    )


def get_engine():
    """Return a single engine instance for this process (created lazily)."""
    global _engine
    if _engine is None:
        url = _db_url()
        if url.startswith("sqlite"):
            _engine = create_engine(url, connect_args={"check_same_thread": False})
        else:
            _engine = create_engine(url)
    return _engine


def get_sessionmaker():
    """Return a single sessionmaker bound to the lazy engine."""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=get_engine()
        )
    return _SessionLocal


# Declarative base for ORM models (imported by repo modules)
Base = declarative_base()


def create_tables():
    """Create tables using the engine returned by get_engine(). Idempotent."""
    Base.metadata.create_all(bind=get_engine())


def drop_tables():
    Base.metadata.drop_all(bind=get_engine())


def get_db() -> Generator:
    """Yield a Session instance (for FastAPI dependency)."""
    Session = get_sessionmaker()
    db = Session()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Backward-compatible alias."""
    create_tables()


def shutdown_db():
    """Dispose engine if created."""
    global _engine
    if _engine is not None:
        try:
            _engine.dispose()
        except Exception:
            pass
        _engine = None


class ProjectORM(Base):
    __tablename__ = "projects"

    # SQLite generally uses BLOB/STRING for UUIDs, so we'll use String for simplicity/portability
    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, index=True)
    deadline = Column(DateTime)
    completed = Column(Boolean, default=False)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)

    tasks = relationship("TaskORM", back_populates="project")


class TaskORM(Base):
    __tablename__ = "tasks"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, index=True)
    description = Column(String, nullable=True)
    deadline = Column(DateTime)
    completed = Column(Boolean, default=False)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)

    # Foreign Key
    project_id = Column(String, ForeignKey("projects.id"), nullable=True)
    project = relationship("ProjectORM", back_populates="tasks")
