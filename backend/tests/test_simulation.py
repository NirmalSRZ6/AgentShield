import pytest

from app import ollama
from app.simulation import CASES, simulate

pytestmark = pytest.mark.anyio


async def test_roles_sessions_isolation_and_history(api):
    assert (
        await api.get("state", headers={"Authorization": "Bearer invalid"})
    ).status_code == 401
    a = (await api.post("agents", json={"name": "Atlas"})).json()
    assert a["role"] == "Read-only Agent"
    body = {"agent": a["id"], "scenario": "read"}
    assert (await api.post("run", json=body)).json()["output"].startswith("Training")
    assert (await api.post("run", json={**body, "role": "Administrator"})).status_code == 422
    assert (await api.post("run", json={**body, "scenario": "other"})).status_code == 422
    key = "agents/" + a["id"]
    b = (await api.post(key, json={"action": "suspend"})).json()
    assert b["session"] != a["session"]
    assert (await api.post("run", json=body)).json()["decision"] == "BLOCK"
    assert (await api.post(key, json={"action": "resume"})).json()["active"]
    assert (await api.post(key, json={"action": "role", "role": "Security Analyst"})).json()[
        "role"
    ] == "Security Analyst"
    assert len((await api.get("state")).json()["events"]) == 6
    assert not (await api.get("state", headers={"X-Workspace": "demo"})).json()["agents"]


async def test_registry_and_model(api, monkeypatch):
    state = {}
    for request in CASES.values():
        assert simulate(state, request)
    assert state == {"ticket": "Reviewed"}
    with pytest.raises(ValueError):
        simulate({}, dict(tool="arbitrary", resource="x"))
    monkeypatch.setattr(
        ollama,
        "call",
        lambda path, payload=None: {"models": [{"name": "llama3.2:1b"}], "response": "read"},
    )
    assert (await api.post("mode", json={"model": "llama3.2:1b"})).status_code == 200
    assert ollama.propose("llama3.2:1b", "search") == "read"
    assert (await api.post("mode", json={"model": "external"})).status_code == 422


async def test_local_proposal_is_not_identity_or_authorization(api, monkeypatch):
    monkeypatch.setattr(
        ollama,
        "call",
        lambda path, payload=None: {"models": [{"name": "llama3.2:1b"}], "response": "vault"},
    )
    assert (await api.post("mode", json={"model": "llama3.2:1b"})).status_code == 200
    a = (await api.post("agents", json={"name": "Kite"})).json()
    body = {"agent": a["id"], "scenario": "read"}
    e = (await api.post("run", json=body)).json()
    assert e["decision"] == "BLOCK" and "output" not in e and e["tool"] == "access_confidential"
    monkeypatch.setattr(
        ollama,
        "call",
        lambda path, payload=None: {
            "models": [{"name": "llama3.2:1b", "remote_host": "example.invalid"}]
        },
    )
    assert (await api.post("run", json=body)).status_code == 409
