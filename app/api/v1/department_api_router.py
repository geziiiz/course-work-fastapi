from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession
from app.database.session import get_session
from app.core.security import get_current_user
from app.controllers.department_controllers import DepartmentController
from app.schemas.department_schema import *
from app.models.user import User
import logging
router = APIRouter(prefix="/departments", tags=["Departments"])
@router.get("/", summary="Список отделов")
async def get_all_departments(session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    departments = await DepartmentController.get_departments(session, current_user)
    if departments is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Отделы не найдены")
    return departments
@router.post("/", summary="Создать отдел")
async def create_department(data: DepartmentBase, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    department = await DepartmentController.create_department(session, data, current_user)
    if department is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Ошибка создания отдела")
    return department
@router.put("/{department_id}", summary="Обновить отдел")
async def update_department(department_id: int, data: DepartmentBase, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    department = await DepartmentController.update_department(session, department_id, data, current_user)
    if department is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Отдел не найден")
    if logging.error(f"Отдел с ID {department_id} уже имеет имя '{data.name}'"):
        logging.info(f"Отдел с ID {department_id} уже имеет имя '{data.name}'")
        return department
    return department
@router.delete("/{department_id}", summary="Удалить отдел")
async def delete_department(department_id: int, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    success = await DepartmentController.delete_department(session, department_id, current_user)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Отдел не найден")
    return {"message": "Отдел успешно удалён"}

