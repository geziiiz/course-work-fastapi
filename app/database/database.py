from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine
from sqlmodel import SQLModel
from app.core.config import DATABASE_URL
from app.models import *

database_url = make_url(DATABASE_URL)
if database_url.drivername in {
    "postgres",
    "postgresql",
    "postgresql+psycopg",
    "postgresql+psycopg2",
}:
    database_url = database_url.set(drivername="postgresql+asyncpg") 

engine = create_async_engine(
    database_url,
    echo=False,
    pool_pre_ping=True,
    pool_recycle=3600,
)


async def init_db():
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)


async def close_db():
    await engine.dispose()