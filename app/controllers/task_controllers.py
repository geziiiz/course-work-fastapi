import logging
from sqlmodel import Session, select, delete
from app.models.task import Task
from app.models.user import User
from app.schemas.task_schema import *
from app.core.security import hash_password, verify_password, get_current_user
from fastapi import Depends
from fastapi.security import HTTPBearer
from datetime import datetime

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
    @staticmethod
    def get_my_done_task(session: Session, current_user: User, status: int = 3)-> list[Task]:
            try:
                if current_user is None:
                    logging.warning("Текущий пользователь не найден")
                    return None
                current_user_id = current_user.id
                return list(session.exec(select(Task).where(Task.assignee_id == current_user_id).where(Task.status_id == status)).all())
            except Exception as e:
                 logging.error(f"Ошибка получения выполненных задач пользователя: {e}")
                 return None
    @staticmethod
    def get_my_to_do_task(session: Session, current_user: User, status: int = 1)-> list[Task]:
            try:
                if current_user is None:
                    logging.warning("Текущий пользователь не найден")
                    return None
                current_user_id = current_user.id
                return list(session.exec(select(Task).where(Task.assignee_id == current_user_id).where(Task.status_id == status)).all())
            except Exception as e:
                 logging.error(f"Ошибка получения невыполненных задач пользователя: {e}")
                 return None
    @staticmethod
    def get_overdue_task(session: Session, current_user: User) -> list[Task]:
        """
        Возвращает просроченные задачи.
        """
        try:
            if current_user is None:
                logging.warning("Текущий пользователь не найден")
                return None
            now = datetime.now()
            role_id = current_user.role_id
            if role_id == 4:
                return list(session.exec(select(Task).where(Task.assignee_id == current_user.id).where(Task.deadline < now)).all())
            elif role_id == 3:
                if current_user.department_id is None:
                    logging.warning(f"Руководитель отдела ID={current_user.id} не привязан к подразделению")
                    return []

                department_employee_ids = session.exec(select(User.id).where(User.department_id == current_user.department_id)).all()
                return list(session.exec(select(Task).where(Task.deadline < now).where(Task.assignee_id.in_(department_employee_ids))).all())

            elif role_id in (1, 2):
                return list(session.exec(select(Task).where(Task.deadline < now)).all())
            else:
                logging.warning(f"Неизвестная роль: {role_id}")
                return None
        except Exception as e:
            logging.error(f"Ошибка получения просроченных задач: {e}")
            return None
    @staticmethod
    def create_task(session: Session, current_user: User, data: TaskBase) -> Task:
        """Создаёт задачу без назначения исполнителя. Назначить можно позже через assign_task."""
        try:
            if current_user is None:
                logging.warning("Текущий пользователь не найден")
                return None
            elif current_user.role_id == 4:
                logging.warning(f"Работник с ID {current_user.id} не имеет прав на создание задачи: {current_user.role_id}")
                return None

            task = Task(
                title=data.title,
                description=data.description,
                status_id=data.status_id,
                priority_id=data.priority_id,
                deadline=data.deadline,
                author_id=current_user.id,
            )

            session.add(task)
            session.commit()
            session.refresh(task)
            return task
        except Exception as e:
            session.rollback()
            logging.error(f"Ошибка создания задачи: {e}")
            return None
    @staticmethod
    def assign_task(session: Session, current_user: User, task_id: int, assignee_id: int) -> Task:
        """Назначает исполнителя задачи. None – если задача или пользователь не найдены."""
        try:
            task = session.get(Task, task_id)
            if not task:
                logging.warning(f"Задача с ID {task_id} не найдена")
                return None

            assignee = session.get(User, assignee_id)
            if not assignee:
                logging.warning(f"Пользователь с ID {assignee_id} не найден")
                return None
            if current_user is None:
                logging.warning("Текущий пользователь не найден")
                return None
            elif current_user.role_id == 4:
                logging.warning(f"Работник с ID {current_user.id} не имеет прав на распределение задачи: {current_user.role_id}")
                return None
            elif current_user.role_id == 3:
                user_department_id = session.get(User, assignee_id).department_id
                if user_department_id != current_user.department_id:
                    logging.warning(f"Руководитель с ID {current_user.id} не может назначить задачу пользователю из другого отдела")
                    return None
                else:
                    task.assignee_id = assignee_id
                    session.add(task)
                    session.commit()
                    session.refresh(task)
            return task
        except Exception as e:
            session.rollback()
            logging.error(f"Ошибка назначения исполнителя задачи: {e}")
            return None
    @staticmethod
    def update_task(session: Session, current_user: User, task_id: int, data: TaskBase) -> Task:
        """Редактирует задачу. None – если задача не найдена или нет прав."""
        try:
            if current_user is None:
                logging.warning("Текущий пользователь не найден")
                return None
            elif current_user.role_id == 1:
                logging.warning(f"Пользователь с ID {current_user.id} не имеет прав на редактирование задачи: {current_user.role_id}")
                return None

            task = session.get(Task, task_id)
            if not task:
                logging.warning(f"Задача с ID {task_id} не найдена")
                return None

            
            if current_user.role_id == 2 and current_user.department_id is not None:
                if task.author_id != current_user.id:
                    author = session.get(User, task.author_id)
                    if author is None or author.department_id != current_user.department_id:
                        logging.warning(f"Пользователь с ID {current_user.id} не может редактировать задачу из другого отдела")
                        return None
            for key, value in data.dict(exclude_unset=True).items():
                setattr(task, key, value)

            session.add(task)
            session.commit()
            session.refresh(task)
            return task
        except Exception as e:
            session.rollback()
            logging.error(f"Ошибка редактирования задачи: {e}")
            return None

    @staticmethod
    def delete_task(session: Session, current_user: User, task_id: int) -> bool:
        """Удаляет задачу. False – если задача не найдена или нет прав."""
        try:
            if current_user is None:
                logging.warning("Текущий пользователь не найден")
                return False
            elif current_user.role_id == 1:
                logging.warning(f"Пользователь с ID {current_user.id} не имеет прав на удаление задачи: {current_user.role_id}")
                return False

            task = session.get(Task, task_id)
            if not task:
                logging.warning(f"Задача с ID {task_id} не найдена")
                return False


            if current_user.role_id == 2 and current_user.department_id is not None:
                author = session.get(User, task.author_id)
                if author is None or author.department_id != current_user.department_id:
                    logging.warning(f"Пользователь с ID {current_user.id} не может удалять задачу из другого отдела")
                    return False

            session.delete(task)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            logging.error(f"Ошибка удаления задачи: {e}")
            return False