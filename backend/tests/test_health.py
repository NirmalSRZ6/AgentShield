import sqlite3

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://127.0.0.1"
    ) as session:
        yield session


async def test_live(client):
    response = await client.get("/api/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["cache-control"] == "no-store"


async def test_ready(client):
    response = await client.get("/api/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "sqlite": "ok"}
    assert response.headers["cache-control"] == "no-store"


async def test_sqlite_error_is_redacted_and_does_not_break_liveness(client, monkeypatch):
    def fail_connect(*args, **kwargs):
        raise sqlite3.OperationalError("synthetic private detail")

    monkeypatch.setattr(sqlite3, "connect", fail_connect)
    response = await client.get("/api/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "sqlite": "unavailable"}
    assert response.headers["cache-control"] == "no-store"
    assert (await client.get("/api/health/live")).status_code == 200


async def test_rejects_unrecognized_host(client):
    response = await client.get("/api/health/live", headers={"host": "example.invalid"})
    assert response.status_code == 400


async def test_no_cross_origin_grant(client):
    response = await client.get(
        "/api/health/live", headers={"origin": "https://example.invalid"}
    )
    assert "access-control-allow-origin" not in response.headers


@pytest.mark.parametrize("path", ["/api/health/live", "/api/health/ready"])
async def test_probes_are_read_only(client, path):
    assert (await client.post(path)).status_code == 405


async def test_no_execution_route(client):
    assert (await client.post("/api/tools/execute")).status_code == 404
