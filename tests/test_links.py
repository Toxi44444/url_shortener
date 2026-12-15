from types import SimpleNamespace

import api.routes.links as links_module
from api.models.links import Link
from tests.conftest import FakeResult


def test_create_link(client, fake_session, fake_user, monkeypatch):
    monkeypatch.setattr(links_module, "generate_short_code", lambda: "abc123")
    link = Link(
        id=1,
        original_url="https://example.com/page",
        short_code="abc123",
        clicks_count=0,
        user_id=fake_user.id,
    )
    fake_session.execute_results = [FakeResult([link])]

    response = client.post(
        "/links/",
        json={"original_url": "https://example.com/page"},
    )

    assert response.status_code == 201
    assert response.json()["short_code"] == "abc123"
    assert response.json()["user_id"] == fake_user.id
    assert len(fake_session.executed_statements) == 1


def test_create_link_retries_when_short_code_is_taken(
    client, fake_session, fake_user, monkeypatch
):
    codes = iter(["taken1", "new123"])
    monkeypatch.setattr(links_module, "generate_short_code", lambda: next(codes))
    link = Link(
        id=2,
        original_url="https://example.com/page",
        short_code="new123",
        clicks_count=0,
        user_id=fake_user.id,
    )
    fake_session.execute_results = [FakeResult([]), FakeResult([link])]

    response = client.post(
        "/links/",
        json={"original_url": "https://example.com/page"},
    )

    assert response.status_code == 201
    assert response.json()["short_code"] == "new123"
    assert len(fake_session.executed_statements) == 2
    codes_used = [
        statement.compile().params["short_code"]
        for statement in fake_session.executed_statements
    ]
    assert codes_used == ["taken1", "new123"]


def test_create_link_returns_service_unavailable_after_retries(
    client, fake_session, monkeypatch
):
    monkeypatch.setattr(links_module, "generate_short_code", lambda: "taken1")
    fake_session.execute_results = [FakeResult([]) for _ in range(5)]

    response = client.post(
        "/links/",
        json={"original_url": "https://example.com/page"},
    )

    assert response.status_code == 503
    assert len(fake_session.executed_statements) == 5


def test_redirect_increments_clicks_atomically(client, fake_session):
    fake_session.scalar_results = ["https://example.com/"]

    response = client.get("/abc123", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "https://example.com/"
    statement = fake_session.scalar_statements[0]
    assert "links.clicks_count +" in str(statement)


def test_redirect_missing_link_returns_404(client, fake_session):
    fake_session.scalar_results = [None]

    response = client.get("/missing")

    assert response.status_code == 404
    assert response.json()["detail"] == "Ссылка не найдена"


def test_get_links_returns_only_result_values(client, fake_session):
    links = [
        Link(
            id=1,
            original_url="https://example.com/1",
            short_code="one111",
            clicks_count=0,
            user_id=42,
        ),
        Link(
            id=2,
            original_url="https://example.com/2",
            short_code="two222",
            clicks_count=2,
            user_id=42,
        ),
    ]
    fake_session.execute_result = FakeResult(links)

    response = client.get("/links/")

    assert response.status_code == 200
    assert [item["short_code"] for item in response.json()] == ["one111", "two222"]


def test_delete_own_link(client, fake_session, fake_user):
    link = Link(
        id=1,
        original_url="https://example.com/",
        short_code="abc123",
        clicks_count=0,
        user_id=fake_user.id,
    )
    fake_session.scalar_results = [link]

    response = client.delete("/links/abc123")

    assert response.status_code == 204
    assert fake_session.deleted == [link]


def test_delete_foreign_link_returns_403(client, fake_session):
    link = Link(
        id=1,
        original_url="https://example.com/",
        short_code="abc123",
        clicks_count=0,
        user_id=99,
    )
    fake_session.scalar_results = [link]

    response = client.delete("/links/abc123")

    assert response.status_code == 403
    assert response.json()["detail"] == "Нельзя удалить чужую ссылку"
