import pytest
from httpx import ASGITransport, AsyncClient

from app import db
from app.api import lab
from app.limits import Limits
from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def tempdb(tmp_path, monkeypatch):
    app.state.limits = Limits()
    monkeypatch.setattr(db, "ROOT", tmp_path)


@pytest.fixture
async def api():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://127.0.0.1/api/lab/",
        headers={"Authorization": "Bearer " + lab.TOKEN, "X-Workspace": "local"},
    ) as c:
        yield c
