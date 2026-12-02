from fastapi import APIRouter, Depends, HTTPException, status
from fastapi_pagination import Page, Params
from sqlmodel.ext.asyncio.session import AsyncSession
from app.database.session import get_session
from app.controllers.user_cotrollers import UserController
from app.schemas.user_schemas import UserRead, UserCreate, UserUpdate
from app.models.user import User
from app.core.security import get_current_user


router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/", summary="Список пользователей с пагинацией")
async def get_all_users(
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user)):
    return await UserController.get_all_users(session, current_user)
@router.get("/search", summary="Поиск пользователей по фамилии")
async def search_users(surname: str, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    user = await UserController.get_user_by_last_name(session, surname, current_user)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")
    return user
@router.post("/register", response_model=UserRead, status_code=201)
async def post_user(data: UserCreate, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    user = await UserController.add_user(data, session, current_user)
    if user is None:
        raise HTTPException(409, f"Email '{data.email}' уже занят")
    return user
@router.delete("/{user_id}", summary="Удалить пользователя по ID")
async def delete_user(user_id: int, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    success = await UserController.delete_user(session, user_id, current_user)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")
    return {"message": "Пользователь успешно удалён"}
@router.put("/{user_id}", response_model=UserRead, summary="Обновить пользователя по ID")
async def update_user(user_id: int, data: UserUpdate, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)):
    user = await UserController.update_user(session, user_id, data, current_user)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")
    return user