"""Async database connection layer using SQLAlchemy 2.x + asyncpg."""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_support",
)


engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=3600,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db():
    """FastAPI dependency injection for async database sessions."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


@asynccontextmanager
async def get_db_context():
    """Async context manager for use in Kafka workers."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def check_db_connection() -> bool:
    """Verify database connectivity. Returns True if connected, False otherwise."""
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def init_db() -> None:
    """Initialize database by executing schema.sql."""
    schema_path = Path(__file__).parent.parent.parent / "schema.sql"
    with open(schema_path, "r") as f:
        schema_sql = f.read()

    async with engine.begin() as conn:
        statements = schema_sql.split(";")
        for statement in statements:
            statement = statement.strip()
            if not statement:
                continue
            try:
                await conn.execute(text(statement))
            except Exception as e:
                print(f"Warning: Failed to execute statement: {e}")
                print(f"Statement: {statement[:100]}...")
