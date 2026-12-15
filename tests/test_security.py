import asyncio

import jwt
import pytest

from api.auth.security import (
    create_access_token,
    get_user_id_from_token,
    hash_password,
    verify_password,
)


def test_password_hash_and_verification():
    password = "strong-password"
    hashed_password = asyncio.run(hash_password(password))

    assert hashed_password != password
    assert asyncio.run(verify_password(password, hashed_password))
    assert not asyncio.run(verify_password("wrong-password", hashed_password))


def test_access_token_round_trip():
    token = create_access_token(123)

    assert get_user_id_from_token(token) == 123


def test_token_with_invalid_subject_is_rejected():
    token = create_access_token(123)
    payload = jwt.decode(
        token,
        __import__("api.auth.security", fromlist=["SECRET_KEY"]).SECRET_KEY,
        algorithms=["HS256"],
    )
    payload["sub"] = "not-an-id"

    security_module = __import__("api.auth.security", fromlist=["SECRET_KEY"])
    invalid_token = jwt.encode(
        payload,
        security_module.SECRET_KEY,
        algorithm="HS256",
    )

    with pytest.raises(jwt.InvalidTokenError):
        get_user_id_from_token(invalid_token)
