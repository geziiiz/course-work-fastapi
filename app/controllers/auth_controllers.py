import logging
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from app.models.user import User
from app.schemas.user_schemas import *
from app.core.security import hash_password, verify_password
from fastapi_pagination.ext.sqlmodel import paginate
from fastapi_pagination import Page, Params
from fastapi import HTTPException, status
logger = logging.getLogger(__name__)

class AuthController: 
    @staticmethod
    async def authenticate(email: str, user_password: str, session: AsyncSession) -> User | None:
        """Проверяет авторизационные данные (email + пароль)"""
        try:
            sql=select(User).where(User.email == email)
            result = await session.exec(sql)
            user = result.first()
        except Exception as e:
            logger.exception(f"Ошибка авторизации: {repr(e)}")
            return None
        if user is None:
            logger.info(f"ошибка авторизации: {email} не существует")
            return None
        if not verify_password(user_password, user.password):
            logger.info(f"Ошибка авторизации: неверный пароль {user_password}")
            return None
        return user