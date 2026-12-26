import pytest

from app.api import lab
from app.limits import Budget
from app.main import app

pytestmark = pytest.mark.anyio


async def test_expired_operator_loses_all_admin_access(api, monkeypatch):
    monkeypatch.setattr(lab, "EXPIRES", 0)
    for method, path in [
        ("GET", "state"),
        ("GET", "models"),
        ("POST", "agents"),
        ("POST", "policies"),
        ("POST", "reviews/test"),
        ("POST", "reports/json"),
    ]:
        r = await api.request(method, path)
        assert r.status_code == 401 and r.headers["www-authenticate"] == "Bearer"
        assert lab.TOKEN not in r.text


async def test_auth_throttle_and_recovery(api, monkeypatch):
    monkeypatch.setattr("app.limits.monotonic", lambda: 100)
    bad = {"Authorization": "Bearer invalid", "X-Forwarded-For": "192.0.2.1"}
    for _ in range(20):
        assert (await api.get("state", headers=bad)).status_code == 401
    bad["X-Forwarded-For"] = "192.0.2.2"
    limited = await api.get("state", headers=bad)
    assert limited.status_code == 429 and limited.headers["retry-after"] == "60"
    assert (await api.get("state")).status_code == 200
    monkeypatch.setattr("app.limits.monotonic", lambda: 160)
    assert (await api.get("state", headers=bad)).status_code == 401


async def test_separate_budgets(api):
    app.state.limits.expensive = Budget(1)
    app.state.limits.operator = Budget(3)
    assert (await api.post("reports/preview", json={})).status_code == 200
    assert (await api.post("reports/json", json={})).status_code == 429
    assert (await api.get("verify")).status_code == 200
    assert (await api.get("state")).status_code == 429
    assert (await api.get("http://127.0.0.1/api/health/live")).status_code == 200


async def test_browser_boundary(api):
    assert not app.debug
    for path in ("/docs", "/openapi.json", "/redoc"):
        assert (await api.get("http://127.0.0.1" + path)).status_code == 404
    for origin in ("null", "https://example.invalid", "http://127.0.0.1:8080"):
        r = await api.get("state", headers={"Origin": origin})
        assert r.status_code == 403
        assert "access-control-allow-origin" not in r.headers
        assert r.headers["referrer-policy"] == "no-referrer"
        assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
        assert r.headers["cache-control"] == "no-store"
        assert r.headers["x-content-type-options"] == "nosniff"
        assert r.headers["cross-origin-resource-policy"] == "same-origin"
        assert "camera=()" in r.headers["permissions-policy"]
