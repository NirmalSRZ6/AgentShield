import pytest

from app import db

pytestmark = pytest.mark.anyio


async def test_demo_is_opt_in_isolated_and_repeat_safe(api):
    assert (await api.post("demo", json={})).status_code == 403
    headers = {"X-Workspace": "demo"}
    assert (await api.post("demo", json={}, headers=headers)).json()["requests"] == 20
    assert (await api.post("demo", json={}, headers=headers)).status_code == 409
    data = (await api.get("state", headers=headers)).json()
    assert len(data["agents"]) == 5 and data["integrity"]["ok"]
    assert {e.get("decision") for e in data["events"]} == {
        None,
        "BLOCK",
        "ALLOW",
        "REQUIRE APPROVAL",
    }
    assert not (await api.get("state")).json()["events"]
    assert (db.ROOT / "demo.sqlite3").stat().st_size > 0


async def test_no_agent_authority(api):
    for path in [
        "agents",
        "scoring",
        "reviews/example",
        "controls",
        "mode",
        "policies",
        "mcp",
        "reports/json",
    ]:
        assert (
            await api.post(path, headers={"Authorization": "Bearer agent"}, json={})
        ).status_code == 401
    assert (
        await api.post(
            "agents", json={"name": "Atlas", "role": "Administrator", "approved": True}
        )
    ).status_code == 422


async def test_healthy_static_build_when_present(api):
    from app.main import DIST

    if not (DIST / "index.html").exists():
        pytest.skip("Build the React client first")
    res = await api.get("http://127.0.0.1:8000/")
    assert res.status_code == 200
    assert (
        "AgentShield" in res.text
        and "frame-ancestors" in res.headers["content-security-policy"]
    )
