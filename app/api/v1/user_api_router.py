from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession
from app.database.session import get_session
from app.controllers.user_cotrollers import UserController
from app.schemas.user_schemas import *

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/", summary="Список пользователей")
async def get_all_users(session: AsyncSession = Depends(get_session)):
    users = await UserController.get_all_users(session)
    if users is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пользователи не найдены")
    return users
@router.get("/search", summary="Поиск пользователей по фамилии", response_model=UserSearch)
async def search_users(surname: str, session: AsyncSession = Depends(get_session)):
    user = await UserController.get_user_by_last_name(session, surname)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")
    return user
@router.post("/register", response_model=UserRead, status_code=201)
async def post_user(data: UserCreate, session: AsyncSession = Depends(get_session)):
    user = await UserController.add_user(data, session)
    if user is None:
        raise HTTPException(409, f"Email '{data.email}' уже занят")
    return user
@router.delete("/{user_id}", summary="Удалить пользователя по ID")
async def delete_user(user_id: int, session: AsyncSession = Depends(get_session)):
    success = await UserController.delete_user(session, user_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")
    return {"message": "Пользователь успешно удалён"}
@router.put("/{user_id}", response_model=UserRead, summary="Обновить пользователя по ID")
async def update_user(user_id: int, data: UserUpdate, session: AsyncSession = Depends(get_session)):
    user = await UserController.update_user(session, user_id, data)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")
    return user