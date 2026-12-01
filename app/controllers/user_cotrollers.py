import logging
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from app.models.user import User
from app.schemas.user_schemas import *
from app.core.security import hash_password, verify_password

logger = logging.getLogger(__name__)

class UserController:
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
    @staticmethod
    async def get_user_by_last_name(session: AsyncSession, last_name: str) -> User:
        try:
            result = await session.exec(select(User).where(User.surname == last_name))
            return result.first()
        except Exception as e:
            logger.error(f"Ошибка при получении пользователя по фамилии {last_name}: {e}")
            return None
    @staticmethod
    async def get_all_users(session: AsyncSession) -> list[User]:
        try:
            result = await session.exec(select(User))
            return list(result.all())
        except Exception as e:
            logger.error(f"Error fetching all users: {e}")
            return None
    @staticmethod
    async def add_user(data: UserCreate, session: AsyncSession):
        """Создаёт профиль. None — если email уже занят."""
        try:
            result = await session.exec(
                select(User).where(User.email == data.email)
            )
            existing = result.first()
            if existing:
                logger.warning(f"Cannot add profile: email {data.email} is already taken")
                return None

            profile = User(
                email=data.email,
                password=hash_password(data.password),
                surname=data.surname,
                name=data.name,
                patronymic=data.patronymic,
                role_id=data.role_id,
                department_id=data.department_id
            )
            session.add(profile)
            await session.commit()
            await session.refresh(profile)
            return profile

        except Exception as e:
            await session.rollback()
            logger.exception(f"Cannot add user: {repr(e)}")
            return None
    @staticmethod
    async def delete_user(session: AsyncSession, user_id: int) -> bool:
        """Удаляет профиль. True — если удаление прошло успешно."""
        try:
            user = await session.get(User, user_id)
            if not user:
                logger.warning(f"Cannot delete profile: user with ID {user_id} does not exist")
                return False

            await session.delete(user)
            await session.commit()
            return True
        except Exception as e:
            await session.rollback()
            logger.exception(f"Cannot delete user with ID {user_id}: {repr(e)}")
            return False
    @staticmethod
    async def update_user(session: AsyncSession, user_id: int, data: UserUpdate) -> User:
        """Обновляет профиль. None — если пользователь не найден."""
        try:
            user = await session.get(User, user_id)
            if not user:
                logger.warning(f"Cannot update profile: user with ID {user_id} does not exist")
                return None

            for key, value in data.dict(exclude_unset=True).items():
                if key == "password":
                    value = hash_password(value)
                setattr(user, key, value)

            session.add(user)
            await session.commit()
            await session.refresh(user)
            return user
        except Exception as e:
            await session.rollback()
            logger.exception(f"Cannot update user with ID {user_id}: {repr(e)}")
            return None