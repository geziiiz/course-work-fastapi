
from sqlmodel.ext.asyncio.session import AsyncSession
from .database import engine


async def get_session():
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session
        
