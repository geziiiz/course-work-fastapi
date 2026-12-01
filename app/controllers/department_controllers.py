import logging
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from app.models.user import User
from app.models.departments import Department
from app.schemas.department_schema import *
from app.core.security import hash_password, verify_password

class DepartmentController:
    @staticmethod
    async def get_departments(session: AsyncSession) -> list[Department]:
        """Возвращает список всех отделов"""
        try:
            result = await session.exec(select(Department))
            return list(result.all())
        except Exception as e:
            logging.error(f"Error fetching all departments: {e}")
            return None
    @staticmethod
    async def create_department(session: AsyncSession, data: DepartmentBase) -> Department:
        """Создает отдел"""
        try:
            department = Department(
                name=data.name
            )
            session.add(department)
            await session.commit()
            await session.refresh(department)
            return department
        except Exception as e:
            logging.error(f"Ошибка создания отдела: {e}")
            return None
    @staticmethod
    async def update_department(session: AsyncSession, department_id: int, data: DepartmentBase) -> Department:
        """Обновляет отдел"""
        try:
            department = await session.get(Department, department_id)
            if not department:
                logging.warning(f"Отдел с ID {department_id} не найден для обновления")
                return None
            if data.name == department.name:
                logging.info(f"Отдел с ID {department_id} уже имеет имя '{data.name}'")
                return None
            for key, value in data.dict(exclude_unset=True).items():
                setattr(department, key, value)
            await session.commit()
            await session.refresh(department)
            return department
        except Exception as e:
            await session.rollback()
            logging.error(f"Ошибка обновления отдела с ID {department_id}: {e}")
            return None
    @staticmethod
    async def delete_department(session: AsyncSession, department_id: int) -> bool:
        """Удаляет отдел"""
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
    async def attach_user_to_department(session: AsyncSession, user_id: int, department_id: int) -> bool:
        """Привязывает пользователя к отделу"""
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
        