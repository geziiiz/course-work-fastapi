import logging
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from app.models.user import User
from app.models.departments import Department
from app.schemas.department_schema import *
from app.core.security import hash_password, verify_password
from fastapi import HTTPException, status
from app.core.security import get_current_user
logger = logging.getLogger(__name__)

class DepartmentController:
    @staticmethod
    async def get_departments(session: AsyncSession, current_user: User) -> list[Department]:
        """Возвращает список всех отделов"""
        if current_user is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Текущий пользователь не найден")
        if current_user.role_id == 4 or current_user.role_id == 3:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="У вас нет прав на просмотр отделов")
        result = await session.exec(select(Department))
        return list(result.all())
    @staticmethod
    async def create_department(session: AsyncSession, data: DepartmentBase, current_user: User) -> Department:
        """Создает отдел"""
        if current_user is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Текущий пользователь не найден")
        if current_user.role_id == 4 or current_user.role_id == 3:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="У вас нет прав на создание отделов")
        department_exists = await session.exec(select(Department).where(Department.name == data.name))
        if department_exists.first():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Отдел с именем '{data.name}' уже существует")
        department = Department(
            name=data.name
        )
        session.add(department)
        await session.commit()
        await session.refresh(department)
        return department
    @staticmethod
    async def update_department(session: AsyncSession, department_id: int, data: DepartmentBase, current_user: User) -> Department:
        """Обновляет отдел"""
        if current_user is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Текущий пользователь не найден")
        if current_user.role_id == 4 or current_user.role_id == 3:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="У вас нет прав на обновление отделов")
        department = await session.get(Department, department_id)
        department_exists = await session.exec(select(Department).where(Department.name == data.name))
        if not department:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Отдел не найден")
        if department_exists.first() and department.name != data.name:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Отдел с ID {department_id} уже имеет имя '{data.name}'")
        for key, value in data.dict(exclude_unset=True).items():
            setattr(department, key, value)
        await session.commit()
        await session.refresh(department)
        return department
    @staticmethod
    async def delete_department(session: AsyncSession, department_id: int, current_user: User) -> bool:
        """Удаляет отдел"""
        if current_user is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Текущий пользователь не найден")
        if current_user.role_id == 4 or current_user.role_id == 3:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="У вас нет прав на удаление отделов")
        try:
            department = await session.get(Department, department_id)
            if not department:
                logging.warning(f"Отдел с ID {department_id} не найден для удаления")
                return False
            await session.delete(department)
            await session.commit()
            return True
        except Exception as e:
            await session.rollback()
            logging.error(f"Ошибка удаления отдела с ID {department_id}: {e}")
            return False
    @staticmethod
    async def attach_user_to_department(session: AsyncSession, user_id: int, department_id: int, current_user: User) -> bool:
        """Привязывает пользователя к отделу"""
        if current_user is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Текущий пользователь не найден")
        if current_user.role_id == 4 or current_user.role_id == 3:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="У вас нет прав на привязку пользователей к отделам")
        try:
            user = await session.get(User, user_id)
            department = await session.get(Department, department_id)
            if not user or not department:
                logging.warning(f"Такой пользователь или отдел не найден (user_id: {user_id}, department_id: {department_id})")
                return False
            user.department_id = department_id
            await session.commit()
            return True
        except Exception as e:
            await session.rollback()
            logging.error(f"Ошибка привязки пользователя с ID {user_id} к отделу с ID {department_id}: {e}")
            return False
        