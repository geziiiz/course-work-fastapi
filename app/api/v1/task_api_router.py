from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession
from app.database.session import get_session
from app.controllers.task_controllers import TaskController
from app.schemas.task_schema import TaskBase, TaskAssign
from app.core.security import get_current_user
from app.models.user import User

router = APIRouter(prefix="/tasks", tags=["Tasks"])

@router.get("/", summary="Список задач текущего пользователя")
async def get_all_my_tasks(session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    tasks = await TaskController.get_all_my_tasks(session, current_user)
    if tasks is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задачи не найдены")
    return tasks
@router.get("/all", summary="Список всех задач (только для Admin и Director)")
async def get_all_tasks(session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    tasks = await TaskController.get_all_tasks(session, current_user)
    if tasks is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задачи не найдены")
    return tasks
@router.get("/report", summary="Отчет по задачам подразделения/предприятия")
async def get_tasks_report(session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    tasks = await TaskController.get_tasks_report(session, current_user)
    if tasks is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Отчет не найден")
    return tasks
@router.post("/", summary="Создать задачу")
async def create_task(data: TaskBase, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    task = await TaskController.create_task(session, current_user, data)
    if task is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Ошибка создания задачи")
    return task
@router.post("/assign", summary="Назначить задачу пользователю")
async def assign_task(data: TaskAssign, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    task = await TaskController.assign_task(session, current_user, data.id, data.assignee_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задача или пользователь не найдены")
    return task
@router.put("/{task_id}", response_model=TaskBase, summary="Обновить задачу")
async def update_task(
    task_id: int,
    data: TaskBase,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    task = await TaskController.update_task(session, current_user, task_id, data)
    if task is None:
        raise HTTPException(status_code=404, detail="Задача не найдена или нет прав")
    return task
@router.get("/{user_id}/tasks/monthly-stats", summary="Процент выполнения задач")
async def get_monthly_task_stats(user_id: int, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    result = await TaskController.get_monthly_stats(session, user_id, current_user)
    return result
@router.delete("/{task_id}", summary="Удалить задачу")
async def delete_task(
    task_id: int,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    success = await TaskController.delete_task(session, current_user, task_id)
    if not success:
        raise HTTPException(status_code=404, detail="Задача не найдена или нет прав")
    return {"message": "Задача успешно удалена"}