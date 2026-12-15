from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from api.auth.depends import get_current_user
from api.database import get_session
from main import app


class FakeAsyncSession:
    def __init__(self):
        self.scalar_results = []
        self.execute_result = None
        self.execute_results = []
        self.scalar_statements = []
        self.executed_statements = []
        self.added = []
        self.deleted = []

    async def scalar(self, statement):
        self.scalar_statements.append(statement)
        if not self.scalar_results:
            return None
        return self.scalar_results.pop(0)

    async def execute(self, statement):
        self.executed_statements.append(statement)
        if self.execute_results:
            return self.execute_results.pop(0)
        return self.execute_result

    def add(self, value):
        self.added.append(value)

    async def commit(self):
        return None

    async def rollback(self):
        return None

    async def refresh(self, value):
        if getattr(value, "id", None) is None:
            value.id = 1
        if hasattr(value, "clicks_count") and value.clicks_count is None:
            value.clicks_count = 0

    async def delete(self, value):
        self.deleted.append(value)


class FakeResult:
    def __init__(self, values):
        self.values = values

    def scalars(self):
        return self

    def all(self):
        return self.values

    def scalar_one_or_none(self):
        return self.values[0] if self.values else None


@pytest.fixture
def fake_session():
    return FakeAsyncSession()


@pytest.fixture
def fake_user():
    return SimpleNamespace(id=42, email="test@example.com")


@pytest.fixture
def client(fake_session, fake_user):
    async def override_session():
        yield fake_session

    async def override_current_user():
        return fake_user

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_current_user] = override_current_user

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
