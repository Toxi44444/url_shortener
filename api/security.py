"""
Модуль безопасности: отвечает за хеширование паролей (через Argon2)
и работу с JWT-токенами (создание при входе и расшифровка при проверке доступа).
"""

import asyncio
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

import os
from dotenv import load_dotenv

# ==========================================
# 1. НАСТРОЙКИ БЕЗОПАСНОСТИ (КОНСТАНТЫ)
# ==========================================
load_dotenv()
SECRET_KEY = os.getenv("JWT_SECRET_KEY") # Секретный ключ для подписи токенов

ALGORITHM = "HS256"                              # Алгоритм шифрования подписи JWT
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24            # Время жизни токена (24 часа)

# Инициализируем инструмент хеширования с рекомендуемыми настройками (Argon2)
password_hash = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = password_hash.hash("dummy-password-for-unknown-users")


# ==========================================
# 2. РАБОТА С ПАРОЛЯМИ
# ==========================================
async def hash_password(password: str) -> str:
    """Превращает сырой пароль в безопасный хеш (выполняется в отдельном потоке, чтобы не тормозить FastAPI)."""
    return await asyncio.to_thread(password_hash.hash, password)


async def verify_password(password: str, hashed_password: str) -> bool:
    """Сверяет введенный пользователем пароль с хешем из базы данных."""
    return await asyncio.to_thread(
        password_hash.verify,
        password,
        hashed_password,
    )


# ==========================================
# 3. РАБОТА С JWT-ТОКЕНАМИ
# ==========================================
def create_access_token(user_id: int) -> str:
    """Генерирует JWT-токен для пользователя с зашитым внутрь ID и временем истечения."""
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {"sub": str(user_id), "exp": expires_at}
    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )


def get_user_id_from_token(token: str) -> int:
    """Расшифровывает токен, проверяет его подлинность и достает оттуда ID пользователя."""
    payload = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        options={"require": ["exp", "sub"]},
    )

    # Проверяем, что внутри поля 'sub' лежит корректное положительное число
    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject.isascii() or not subject.isdecimal():
        raise jwt.InvalidTokenError("Invalid user ID in token")

    user_id = int(subject)
    if user_id < 1:
        raise jwt.InvalidTokenError("Invalid user ID in token")

    return user_id

