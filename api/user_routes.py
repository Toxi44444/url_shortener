from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .database import SessionDep
from .models.users import User
from .schemas.users import RegistrationResponse, TokenResponse, UserCreate, UserLogin
from .security import (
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
# user_data: UserCreate — Pydantic сам проверит, что клиент прислал валидный email и пароль
# session: SessionDep — это готовое подключение к базе данных (через Depends)
async def register_user(
    user_data: UserCreate, session: SessionDep
) -> RegistrationResponse:
    email = str(user_data.email)
    hashed_password = await hash_password(user_data.password)

    # Hash before checking so both existing and new emails pay the password-hashing cost.
    # select(User.id).where(...) — это SQL-запрос "SELECT id FROM users WHERE email = ..."
    existing_user = await session.scalar(
        select(User.id).where(User.email == email)
    )
    if existing_user is not None:
        return RegistrationResponse(detail="Запрос регистрации обработан")

    # ШАГ 2: Создаем нового юзера.
    # Пароль сразу превращаем в нечитаемый хэш через функцию, которую мы разбирали выше!
    user = User(
        email=email,
        hashed_password=hashed_password,
    )
    # Кладем нового юзера в "черновик" сессии (в базу он еще не записался)
    session.add(user)

    # ШАГ 3: Сохраняем изменения в базу данных.
    # Блок try/except тут нужен на случай "гонки запросов": если два человека
    # нажали "Зарегистрироваться" с одним email в одну миллисекунду, база сама
    # заблокирует второго и выкинет IntegrityError (ошибку уникальности).
    try:
        await session.commit()  # Физически записываем юзера в БД
    except IntegrityError:
        await session.rollback()  # Отменяем поломанную транзакцию в базе
        existing_user = await session.scalar(
            select(User.id).where(User.email == email)
        )
        if existing_user is not None:
            return RegistrationResponse(detail="Запрос регистрации обработан")
        raise

    return RegistrationResponse(detail="Запрос регистрации обработан")

@router.post(
    "/login",
    response_model=TokenResponse,  # Обещаем вернуть JSON вида {"access_token": "...", "token_type": "bearer"}
    summary="Вход пользователя",
)
async def login_user(user_data: UserLogin, session: SessionDep) -> TokenResponse:
    email = str(user_data.email)

    # ШАГ 1: Ищем пользователя в базе по email
    user = await session.scalar(select(User).where(User.email == email))

    # Verify against a dummy Argon2 hash when the account does not exist to reduce
    # response-time differences that could otherwise reveal registered emails.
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

    # ШАГ 3: Если пароль подошел — генерируем JWT-токен (зашиваем туда user.id)
    # и отдаем его клиенту. Теперь клиент будет ходить с этим токеном по закрытым страницам.
    return TokenResponse(access_token=create_access_token(user.id))