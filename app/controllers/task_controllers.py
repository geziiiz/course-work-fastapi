import logging
from sqlmodel import Session, select, delete
from app.models.task import Task
from app.models.user import User
from app.schemas.task_schema import *
from app.core.security import hash_password, verify_password, get_current_user
from fastapi import Depends
from fastapi.security import HTTPBearer

bearer_scheme = HTTPBearer()

class TaskController:
    @staticmethod
    def get_all_my_tasks(session: Session, current_user: User) -> list[Task]:
        """Возвращает список всех задач пользователя"""
        try:
            if current_user is None:
                logging.warning("Текущий пользователь не найден")
                return None
            current_user_id = current_user.id
            return list(session.exec(select(Task).where(Task.assignee_id == current_user_id)).all())
        except Exception as e:
            logging.error(f"Ошибка получения текущего пользователя: {e}")
            return None