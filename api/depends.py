"""
Модуль зависимостей (Dependencies): здесь живет "фейс-контроль" приложения —
проверка JWT-токена из заголовка запроса и получение текущего авторизованного пользователя из БД.
"""

from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select

from .database import SessionDep
from .models.users import User
from .security import get_user_id_from_token

# ==========================================
# 1. НАСТРОЙКА СХЕМЫ АВТОРИЗАЦИИ
# ==========================================
# Инструмент FastAPI, который достает токен из заголовка "Authorization: Bearer <токен>".
# auto_error=False позволяет нам самим вернуть кастомную ошибку 401, если заголовок не передан.
bearer_scheme = HTTPBearer(auto_error=False)


# ==========================================
# 2. ФУНКЦИЯ ПОЛУЧЕНИЯ ТЕКУЩЕГО ЮЗЕРА
# ==========================================
async def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    session: SessionDep,
) -> User:
    """Проверяет токен, находит пользователя в базе и возвращает его объект (или выдает 401)."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Проверяем, что заголовок Authorization вообще пришел
    if credentials is None:
        raise unauthorized

    # Расшифровываем токен и достаем user_id
    try:
        user_id = get_user_id_from_token(credentials.credentials)
    except jwt.InvalidTokenError:
        raise unauthorized from None

    # Ищем пользователя с таким ID в базе данных
    user = await session.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise unauthorized

    return user


# ==========================================
# 3. ЯРЛЫК ДЛЯ ИСПОЛЬЗОВАНИЯ В РОУТАХ
# ==========================================
# Позволяет в любом защищенном эндпоинте просто указать параметр `user: CurrentUser`
CurrentUser = Annotated[User, Depends(get_current_user)]
