from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..database import SessionDep
from ..models.users import User
from ..schemas.users import RegistrationResponse, TokenResponse, UserCreate, UserLogin
from ..auth.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/users", tags=["users"])

@router.post(
    "/register",
    response_model=RegistrationResponse,
    summary="Регистрация пользователя",
)
async def register_user(
        user_data: UserCreate, session: SessionDep
) -> RegistrationResponse:
    email = str(user_data.email)
    hashed_password = await hash_password(user_data.password)

    existing_user = await session.scalar(
        select(User.id).where(User.email == email)
    )
    if existing_user is not None:
        return RegistrationResponse(detail="Запрос регистрации обработан")

    user = User(
        email=email,
        hashed_password=hashed_password,
    )

    session.add(user)

    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        existing_user = await session.scalar(
            select(User.id).where(User.email == email)
        )
        if existing_user is not None:
            return RegistrationResponse(detail="Запрос регистрации обработан")
        raise

    return RegistrationResponse(detail="Запрос регистрации обработан")

@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Вход пользователя",
)
async def login_user(user_data: UserLogin, session: SessionDep) -> TokenResponse:
    email = str(user_data.email)

    user = await session.scalar(select(User).where(User.email == email))

    password_hash_to_verify = (
        user.hashed_password if user is not None else DUMMY_PASSWORD_HASH
    )
    password_is_valid = await verify_password(
        user_data.password,
        password_hash_to_verify,
    )
    if user is None or not password_is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return TokenResponse(access_token=create_access_token(user.id))
