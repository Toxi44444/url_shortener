"""
Модуль зависимостей (Dependencies): здесь живет "фейс-контроль" приложения —
проверка JWT-токена из заголовка запроса и получение текущего авторизованного пользователя из БД.
"""

from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select

from ..database import SessionDep
from ..models.users import User
from .security import get_user_id_from_token

bearer_scheme = HTTPBearer(auto_error=False)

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

    if credentials is None:
        raise unauthorized

    try:
        user_id = get_user_id_from_token(credentials.credentials)
    except jwt.InvalidTokenError:
        raise unauthorized from None

    user = await session.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise unauthorized

    return user

CurrentUser = Annotated[User, Depends(get_current_user)]
