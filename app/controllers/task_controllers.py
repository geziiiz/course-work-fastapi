import logging
from sqlmodel import select, func
from sqlmodel.ext.asyncio.session import AsyncSession
from app.models.task import Task, TaskStatus
from app.models.user import User
from app.models.departments import Department
from app.schemas.task_schema import *
from app.core.security import hash_password, verify_password, get_current_user
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer
from datetime import datetime, timezone
from sqlalchemy import case
from typing import Dict, Any
from sqlalchemy.orm import selectinload

bearer_scheme = HTTPBearer()

class TaskController:
    @staticmethod
    async def get_all_my_tasks(session: AsyncSession, current_user: User) -> list[Task]:
        """Возвращает список всех задач пользователя"""
        try:
            if current_user is None:
                logging.warning("Текущий пользователь не найден")
                return None
            current_user_id = current_user.id
            result = await session.exec(select(Task).where(Task.assignee_id == current_user_id))
            return list(result.all())
        except Exception as e:
            logging.error(f"Ошибка получения текущего пользователя: {e}")
            return None
    @staticmethod
    async def get_all_tasks(session: AsyncSession, current_user: User) -> list[Task]:
        """Возвращает список всех задач"""
        if current_user.role_id not in (1, 2):  # Только для Admin и Director
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Недостаточно прав для просмотра всех задач")
        result = await session.exec(select(Task))
        return list(result.all())
    @staticmethod
    async def get_tasks_report(session: AsyncSession, current_user: User ) -> Dict[str, Any]:
        """
        Возвращает структурированный отчет по задачам.
        """
        if current_user.role_id == 4:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="Работники не имеют доступа к отчетам по задачам подразделения")
        
        if current_user.role_id not in [1, 2, 3]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Недостаточно прав для просмотра отчета")

        # 2. Определяем фильтр (все предприятие или только отдел)
        query_filter = None
        
        if current_user.role_id == 3:  
            dept_query = select(User.id).where(User.department_id == current_user.department_id)
            dept_result = await session.exec(dept_query)
            employee_ids = dept_result.all()
            if not employee_ids:
                return {"message": "В вашем подразделении нет сотрудников и задач"}
            
            query_filter = Task.assignee_id.in_(employee_ids)
        base_query = (
            select(Task)
            .order_by(Task.created_at.desc())
        )
        
        if query_filter is not None:
            base_query = base_query.where(query_filter)
        
        now = datetime.now()
        
        
        completed_result = await session.exec(base_query.where(Task.status_id == 3))
        completed_tasks = completed_result.all()
        
        pending_result = await session.exec(base_query.where(Task.status_id == 1))
        pending_tasks = pending_result.all()
        
        overdue_result = await session.exec(
            base_query.where(Task.deadline < now, Task.status_id != 3)
        )
        overdue_tasks = overdue_result.all()

        all_result = await session.exec(base_query)
        all_tasks = all_result.all()
        
        department_name = "Все предприятие"
        if current_user.role_id == 3 and current_user.department_id:
            dept_name_query = select(Department.name).where(Department.id == current_user.department_id)
            dept_name_result = await session.exec(dept_name_query)
            department_name = dept_name_result.first() or "Ваше подразделение"
        
        return {
            "department": department_name,
            "total_tasks": len(all_tasks),
            "completed": len(completed_tasks),
            "pending": len(pending_tasks),
            "overdue": len(overdue_tasks),
            "completion_rate": round((len(completed_tasks) / len(all_tasks) * 100), 2) if all_tasks else 0,
            "tasks": {
                "completed": [
                    {
                        "id": t.id,
                        "title": t.title,
                        "status_id": t.status_id, 
                        "priority_id": t.priority_id,
                        "deadline": str(t.deadline) if t.deadline else None,
                        "assignee_id": t.assignee_id,
                        "author_id": t.author_id,
                    } for t in completed_tasks
                ],
                "pending": [
                    {
                        "id": t.id,
                        "title": t.title,
                        "status_id": t.status_id,
                        "priority_id": t.priority_id,
                        "deadline": str(t.deadline) if t.deadline else None,
                        "assignee_id": t.assignee_id,
                    } for t in pending_tasks
                ],
                "overdue": [
                    {
                        "id": t.id,
                        "title": t.title,
                        "status_id": t.status_id,
                        "priority_id": t.priority_id,
                        "deadline": str(t.deadline) if t.deadline else None,
                        "assignee_id": t.assignee_id,
                    } for t in overdue_tasks
                ],
                "all": [
                    {
                        "id": t.id,
                        "title": t.title,
                        "status_id": t.status_id,
                        "priority_id": t.priority_id,
                        "deadline": str(t.deadline) if t.deadline else None,
                        "assignee_id": t.assignee_id,
                        "author_id": t.author_id,
                    } for t in all_tasks
                ]
            }
        }
    @staticmethod
    async def create_task(session: AsyncSession, current_user: User, data: TaskBase) -> Task:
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
                created_at=datetime.now(timezone.utc),
                author_id=current_user.id,
            )

            session.add(task)
            await session.commit()
            await session.refresh(task)
            return task
        except Exception as e:
            await session.rollback()
            logging.error(f"Ошибка создания задачи: {e}")
            return None
    @staticmethod
    async def assign_task(session: AsyncSession, current_user: User, task_id: int, assignee_id: int) -> Task:
        """Назначает исполнителя задачи. None – если задача или пользователь не найдены."""
        try:
            task = await session.get(Task, task_id)
            if not task:
                logging.warning(f"Задача с ID {task_id} не найдена")
                return None

            assignee = await session.get(User, assignee_id)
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
                user_department_id = assignee.department_id
                if user_department_id != current_user.department_id:
                    logging.warning(f"Руководитель с ID {current_user.id} не может назначить задачу пользователю из другого отдела")
                    return None
                else:
                    task.assignee_id = assignee_id
                    session.add(task)
                    await session.commit()
                    await session.refresh(task)
            elif current_user.role_id in (1, 2):
                task.assignee_id = assignee_id
                session.add(task)
                await session.commit()
                await session.refresh(task)
            return task
        except Exception as e:
            await session.rollback()
            logging.error(f"Ошибка назначения исполнителя задачи: {e}")
            return None
    @staticmethod
    async def get_monthly_stats(session: AsyncSession, target_user_id: int, current_user: User):
        """
        Считает процент выполнения задач. 
        """
        target_user = await session.get(User, target_user_id)
        if not target_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")

        user_role_id = current_user.role_id

        if user_role_id in [1, 2]: 
            pass 
            
        elif user_role_id == 3:
            if current_user.department_id != target_user.department_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN, 
                    detail="Доступ запрещен: вы можете просматривать только сотрудников своего подразделения"
                )
                
        elif user_role_id == 4:
            if current_user.id != target_user_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN, 
                    detail="Доступ запрещен: работник может просматривать только свою статистику"
                )
        else:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Неизвестная роль или недостаточно прав")

        result = await session.exec(select(TaskStatus).where(TaskStatus.name == "done"))
        done_status = result.first()
        if not done_status:
            return {"employee": f"{target_user.surname} {target_user.name}", "stats": []}

        query = (
            select(
                func.extract('year', Task.created_at).label('year'),
                func.extract('month', Task.created_at).label('month'),
                func.count(Task.id).label('total'),
                func.sum(case((Task.status_id == done_status.id, 1), else_=0)).label('completed')
            )
            .where(Task.assignee_id == target_user_id)
            .group_by('year', 'month')
            .order_by('year', 'month')
        )
        
        result = await session.exec(query)
        results = result.all()

        stats = []
        for row in results:
            year, month, total, completed = row
            percentage = (completed / total * 100) if total > 0 else 0.0
            stats.append({
                "month": f"{int(month):02d}.{int(year)}",
                "total_tasks": int(total),
                "completed_tasks": int(completed),
                "percentage": round(percentage, 2)
            })

        return {
            "employee": f"{target_user.surname} {target_user.name} {target_user.patronymic or ''}",
            "stats": stats
        }
    @staticmethod
    async def update_task(session: AsyncSession, current_user: User, task_id: int, data: TaskBase) -> Task:
        """Редактирует задачу.
        - Admin (1) и Director (2): любые задачи
        - Dept_head (3): только задачи сотрудников своего отдела
        - Worker (4): редактирование запрещено
        """
        if current_user is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Текущий пользователь не найден")

        if current_user.role_id == 4:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Работники не имеют прав на редактирование задач")

        task = await session.get(Task, task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задача не найдена")

        if current_user.role_id == 3:

            if task.assignee_id is None:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Нельзя редактировать неназначенную задачу")

            assignee = await session.get(User, task.assignee_id)
            if assignee is None or assignee.department_id != current_user.department_id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Руководитель отдела не может редактировать задачу, назначенную сотруднику из другого отдела")
        for key, value in data.dict(exclude_unset=True).items():
            setattr(task, key, value)
        session.add(task)
        await session.commit()
        await session.refresh(task)
        return task

    @staticmethod
    async def delete_task(session: AsyncSession, current_user: User, task_id: int) -> bool:
        """Удаляет задачу. False – если задача не найдена или нет прав."""
        try:
            if current_user is None:
                logging.warning("Текущий пользователь не найден")
                return False

            task = await session.get(Task, task_id)
            if not task:
                logging.warning(f"Задача с ID {task_id} не найдена")
                return False


            if current_user.role_id == 2 or current_user.role_id == 1:
                author = await session.get(User, task.author_id)
                if author is None or author.department_id != current_user.department_id:
                    logging.warning(f"Пользователь с ID {current_user.id} не может удалять задачу из другого отдела")
                    return False
            elif current_user.role_id == 3:
                if task.assignee_id is None:
                    logging.warning(f"Руководитель с ID {current_user.id} не может удалять неназначенную задачу")
                    return False
                assignee = await session.get(User, task.assignee_id)
                if assignee is None or assignee.department_id != current_user.department_id:
                    logging.warning(f"Руководитель с ID {current_user.id} не может удалять задачу, назначенную сотруднику из другого отдела")
                    return False
            elif current_user.role_id == 4:
                logging.warning(f"Работник с ID {current_user.id} не имеет прав на удаление задачи")
                return False

            await session.delete(task)
            await session.commit()
            return True
        except Exception as e:
            await session.rollback()
            logging.error(f"Ошибка удаления задачи: {e}")
            return False