from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session
from app.database.session import get_session
from app.controllers.task_controllers import TaskController
from app.schemas.task_schema import *
from app.core.security import get_current_user
from app.models.user import User

router = APIRouter(prefix="/tasks", tags=["Tasks"])

@router.get("/", summary="Список задач текущего пользователя")
def get_all_my_tasks(session: Session = Depends(get_session), current_user: User = Depends(get_current_user)):
    tasks = TaskController.get_all_my_tasks(session, current_user)
    if tasks is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задачи не найдены")
    return tasks