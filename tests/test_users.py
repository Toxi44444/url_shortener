import asyncio

from api.auth.security import hash_password
from api.models.users import User
from tests.conftest import FakeAsyncSession


def test_register_new_user(client, fake_session):
    response = client.post(
        "/users/register",
        json={"email": "new@example.com", "password": "password123"},
    )

    assert response.status_code == 200
    assert response.json() == {"detail": "Запрос регистрации обработан"}
    assert len(fake_session.added) == 1
    assert isinstance(fake_session.added[0], User)
    assert fake_session.added[0].email == "new@example.com"


def test_register_existing_user_does_not_add_user(client, fake_session):
    fake_session.scalar_results = [7]

    response = client.post(
        "/users/register",
        json={"email": "existing@example.com", "password": "password123"},
    )

    assert response.status_code == 200
    assert fake_session.added == []


def test_login_returns_token_for_valid_credentials(client, fake_session):
    user = User(
        id=42,
        email="test@example.com",
        hashed_password=asyncio.run(hash_password("password123")),
    )
    fake_session.scalar_results = [user]

    response = client.post(
        "/users/login",
        json={"email": "test@example.com", "password": "password123"},
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_rejects_invalid_password(client, fake_session):
    user = User(
        id=42,
        email="test@example.com",
        hashed_password=asyncio.run(hash_password("password123")),
    )
    fake_session.scalar_results = [user]

    response = client.post(
        "/users/login",
        json={"email": "test@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Неверный email или пароль"
