import csv
import io
import json
from contextlib import asynccontextmanager

import pytest
from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient
from pypdf import PdfReader

from app import db, ollama
from app.api import lab
from app.limits import Budget
from public_demo import create_app

HOST = "training.onrender.com"
ORIGIN = "https://" + HOST
LAB = "/api/lab/"
pytestmark = pytest.mark.anyio


@pytest.fixture
def service(monkeypatch):
    monkeypatch.setenv("AGENTSHIELD_PUBLIC", "1")
    monkeypatch.setattr(ollama, "call", lambda *args: pytest.fail("Model access"))
    return create_app(HOST, assets=None)


@asynccontextmanager
async def client(app):
    async with AsyncClient(
        transport=ASGITransport(app), base_url=ORIGIN, headers={"Origin": ORIGIN}
    ) as c:
        yield c


async def start(c):
    r = await c.post("/api/session", json={})
    assert r.status_code == 200
    token = r.json()["token"]
    c.headers.update({"Authorization": "Bearer " + token, "X-Workspace": "demo"})
    return token


async def test_visitor_boundary_and_end(service, tmp_path):
    async with client(service) as a, client(service) as b:
        key = await start(a)
        assert await start(b) != key
        initial = (await a.get(LAB + "state")).json()
        other = (await b.get(LAB + "state")).json()
        assert len(initial["events"]) == 25 and initial["model"] == "simulation"
        assert other["head"] != initial["head"]
        assert key not in json.dumps(initial) and lab.TOKEN not in json.dumps(initial)
        agent = initial["agents"][0]["id"]
        assert (
            await b.post(LAB + "agents/" + agent, json={"action": "suspend"})
        ).status_code == 404
        assert (await a.post(LAB + "agents", json={"name": "Falcon"})).status_code == 200
        assert len((await a.get(LAB + "state")).json()["agents"]) == 6
        assert (await b.get(LAB + "state")).json()["head"] == other["head"]
        assert (await a.post(LAB + "end", json={})).status_code == 200
        assert (await a.get(LAB + "state")).status_code == 401
        assert (await b.get(LAB + "verify")).json()["ok"]
        assert not list(tmp_path.iterdir())


async def test_no_operator_or_model_interface(service):
    async with client(service) as c:
        await start(c)
        for path in ("models", "mode", "demo", "admin", "tools", "upload"):
            assert (await c.post(LAB + path, json={})).status_code == 404
        assert (await c.get(LAB + "models")).status_code == 404
        for path in ("/docs", "/openapi.json", "/redoc"):
            assert (await c.get(path)).status_code == 404
        assert (await c.post(LAB + "mcp", json={"text": "private"})).status_code == 422
        assert (await c.post(LAB + "mcp", json={})).json()["findings"]
        assert (await c.get(LAB + "state", headers={"X-Workspace": "local"})).status_code == 403
        c.headers["Authorization"] = "Bearer " + lab.TOKEN
        assert (await c.get(LAB + "state")).status_code == 401
        with pytest.raises(HTTPException, match="Missing visitor session"):
            with db.transaction("demo"):
                pytest.fail("No disk fallback permitted")


async def test_visitor_controls_and_exports(service):
    async with client(service) as c:
        await start(c)
        s = (await c.get(LAB + "state")).json()
        agent = s["agents"][0]["id"]
        for task, verdict in [("read", "ALLOW"), ("inject", "BLOCK")]:
            r = await c.post(LAB + "run", json={"scenario": task, "agent": agent})
            assert r.json()["decision"] == verdict
        pending = s["approvals"][0]["id"]
        route = LAB + "reviews/" + pending
        assert (await c.post(route, json={"action": "reject"})).status_code == 200
        assert (await c.post(route, json={"action": "approve"})).status_code == 409
        s = (await c.get(LAB + "state")).json()
        case = s["incidents"][0]["id"]
        assert (await c.get(LAB + "incidents/" + case + "/replay")).status_code == 200
        report = (await c.post(LAB + "reports/json", json={})).json()
        assert report["events"] == s["events"] and report["integrity"]["ok"]
        raw = (await c.post(LAB + "reports/csv", json={})).content
        rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        assert [json.loads(r["detail"]) for r in rows if r["id"]] == s["events"]
        raw = (await c.post(LAB + "reports/pdf", json={})).content
        assert "of 22" in PdfReader(io.BytesIO(raw)).pages[0].extract_text()


async def test_limits_origins_and_headers(service):
    async with client(service) as c:
        r = await c.get("/api/health/ready")
        assert r.json()["sqlite"] == "ok" and r.headers["cache-control"] == "no-store"
        assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
        assert "access-control-allow-origin" not in r.headers
        assert (
            await c.post("/api/session", json={}, headers={"Origin": "null"})
        ).status_code == 403
        assert (await c.post("/api/session", content="{}")).status_code == 415
        assert (await c.post("/api/session", json={"text": "A" * 4096})).status_code == 413
        assert (await c.get("/", headers={"Host": "other.invalid"})).status_code == 400
        assert (await c.post("/api/session", json={"mode": "local"})).status_code == 422
        token = await start(c)
        guest = service.state.pool.visitors[token]
        guest.reports = Budget(1)
        assert (await c.post(LAB + "reports/preview", json={})).status_code == 200
        assert (await c.post(LAB + "reports/pdf", json={})).status_code == 429
        guest.deadline = 0
        assert (await c.get(LAB + "state")).status_code == 401
        assert not service.state.pool.visitors


async def test_restart_drops_sessions(service):
    async with client(service) as c:
        await start(c)
        async with client(create_app(HOST, assets=None)) as restarted:
            restarted.headers.update(c.headers)
            assert (await restarted.get(LAB + "state")).status_code == 401
            await start(restarted)
            assert (await restarted.get(LAB + "verify")).json()["count"] == 25
