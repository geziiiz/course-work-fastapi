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
    async def get_user_by_last_name(session: AsyncSession, last_name: str, current_user: User) -> User:
        if current_user is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Текущий пользователь не найден")
        elif current_user.role_id == 4:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Работники не имеют прав на просмотр пользователей")
        elif current_user.role_id == 3:
            result = await session.exec(
                select(User).where(User.surname == last_name, User.department_id == current_user.department_id)
            )
            if not result:
                logging.warning(f"Сотрудники с фамилией '{last_name}' не найдены в отделе {current_user.department_id}")
        elif current_user.role_id == 2 or current_user.role_id == 1:
            result = await session.exec(select(User).where(User.surname == last_name))
        if not result:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Сотрудники с фамилией '{last_name}' не найдены"
                )
        return result.all()
    @staticmethod
    async def get_all_users(session: AsyncSession, current_user: User):
        """
        Возвращает список всех доступных пользователей
        """
        query = select(User)

        if current_user.role_id == 3:  # Руководитель отдела
            query = query.where(User.department_id == current_user.department_id)
            result = await session.exec(query)
        elif current_user.role_id == 4:  # Работник
            logging.warning(f"Вы не имеете прав доступа для просмотра списка пользователей")
            return []
        elif current_user is None:
            logging.warning(f"Вы не авторизованы для просмотра списка пользователей")
            return []
        else:
            result = await session.exec(query)
        return result.all()
    @staticmethod
    async def add_user(data: UserCreate, session: AsyncSession, current_user: User) -> User | None:
        """Создаёт профиль. None — если email уже занят."""
        if current_user is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Текущий пользователь не найден")
        if current_user.role_id == 4 or current_user.role_id == 3:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="У вас нет прав на создание пользователей")
        else:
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
    @staticmethod
    async def delete_user(session: AsyncSession, user_id: int, current_user: User) -> bool:
        """Удаляет профиль. True — если удаление прошло успешно."""
        if current_user is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Текущий пользователь не найден")
        if current_user.role_id == 4 or current_user.role_id == 3:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="У вас нет прав на удаление пользователей")
        user = await session.get(User, user_id)
        if not user:
            logger.warning(f"Невозможно удалить профиль: пользователь с ID {user_id} не существует")
            return False

        await session.delete(user)
        await session.commit()
        return True
    @staticmethod
    async def update_user(session: AsyncSession, user_id: int, data: UserUpdate, current_user: User) -> User:
        """Обновляет профиль. None — если пользователь не найден."""
        if current_user is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Текущий пользователь не найден")
        if current_user.role_id == 4 or current_user.role_id == 3:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="У вас нет прав на обновление пользователей")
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