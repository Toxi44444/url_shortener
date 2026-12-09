

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# Схема для входящих данных при регистрации нового пользователя
class UserCreate(BaseModel):
    email: EmailStr  # Автоматически проверяет, что строка похожа на реальный email
    password: str = Field(min_length=8, max_length=128)  # Ограничиваем длину пароля (минимум 8 символов)


# Схема для входа в систему (логина)
class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)  # При входе не обязательно требовать 8 символов, достаточно непустой строки


class RegistrationResponse(BaseModel):
    detail: str


# Схема для данных, которые API возвращает клиенту (без пароля!)
class UserResponse(BaseModel):
    # Разрешает Pydantic читать данные напрямую из объектов SQLAlchemy (а не только из словарей)
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr



# Схема ответа при успешной авторизации (выдача JWT-токена)
class TokenResponse(BaseModel):
    access_token: str  # Сам зашифрованный JWT-токен
    token_type: str = "bearer"  # Стандартный тип токена для заголовка Authorization: Bearer <token>