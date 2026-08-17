"""
SQLAlchemy database engine and session management.
Uses SQLite for simplicity; easily swappable to PostgreSQL.
"""
import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.pool import StaticPool

# Ensure data directory exists
Path("data").mkdir(exist_ok=True)

# Load settings without circular import
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/nemotron.db")

# SQLite-specific settings for thread safety
connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    poolclass=StaticPool if DATABASE_URL.startswith("sqlite") else None,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency: yields a DB session and closes it after."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables if they don't exist."""
    from backend.database import models  # noqa: F401 — register models
    Base.metadata.create_all(bind=engine)
