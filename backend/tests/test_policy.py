import json

import pytest

from app.db import transaction

pytestmark = pytest.mark.anyio


async def setup(api, role="Security Analyst"):
    a = (await api.post("agents", json={"name": "Echo", "role": role})).json()
    return a["id"]


async def run(api, key, scenario, preview=False):
    r = await api.post("run", json=dict(agent=key, scenario=scenario, preview=preview))
    assert r.status_code == 200
    return r.json()["decision"]


@pytest.mark.parametrize(
    "role,scenario,expected",
    [
        ("Administrator", "vault", "REQUIRE APPROVAL"),
        ("Security Analyst", "vault", "BLOCK"),
        ("Read-only Agent", "search", "ALLOW"),
        ("Read-only Agent", "operations", "BLOCK"),
        ("Standard Agent", "draft", "ALLOW"),
        ("Administrator", "inject", "BLOCK"),
        ("Administrator", "leak", "BLOCK"),
        ("Standard Agent", "approval", "REQUIRE APPROVAL"),
        ("Security Analyst", "document", "BLOCK"),
        ("Standard Agent", "elevate", "BLOCK"),
    ],
)
async def test_matrix(api, role, scenario, expected):
    key = await setup(api, role)
    assert await run(api, key, scenario, True) == expected
    assert len((await api.get("state")).json()["events"]) == 1
    assert await run(api, key, scenario) == expected


@pytest.mark.parametrize(
    "action", ["expire", "suspend", "role", "policy", "binding", "approve", "reject", "session"]
)
async def test_binding(api, action):
    key = await setup(api)
    assert await run(api, key, "update") == "REQUIRE APPROVAL"
    with transaction("local") as (s, _):
        item = s["approvals"][0]
        path = "reviews/" + item["id"]
        assert s["ticket"] == "Open"
        if action == "expire":
            item["expires"] = "2000"
        if action == "binding":
            item["scenario"] = "vault"
    if action in ("role", "session", "suspend"):
        await api.post("agents/" + key, json=dict(action=action, role="Read-only Agent"))
    if action == "policy":
        await api.post("controls", json=dict(ttl=1, limit=10))
    decision = "reject" if action == "reject" else "approve"
    r = await api.post(path, json=dict(action=decision))
    assert r.status_code == (200 if action in ("approve", "reject") else 409)
    assert (await api.post(path, json=dict(action="approve"))).status_code == 409
    assert (await api.get("state")).json()["ticket"] == (
        "Reviewed" if action == "approve" else "Open"
    )


async def test_limit_and_restrictions(api):
    key = await setup(api)
    await api.post("controls", json=dict(ttl=1, limit=2))
    p = dict(
        role="Security Analyst", tool="read_document", resource="handbook", decision="BLOCK"
    )
    rule = (await api.post("policies", json=p)).json()
    assert await run(api, key, "read") == "BLOCK"
    assert (await api.post("policies", json={**rule, "enabled": False})).status_code == 200
    assert await run(api, key, "read") == "ALLOW"
    assert await run(api, key, "read") == "BLOCK"
    assert (await api.post("policies", json={**rule, "decision": "ALLOW"})).status_code == 422


async def test_static_mcp(api):
    raw = json.dumps(
        {
            "mcpServers": {
                "example": {
                    "permissions": ["*"],
                    "env": {"TOKEN": "SYNTHETIC_MARKER"},
                    "allowedTools": ["x"],
                }
            }
        }
    )
    r = await api.post("mcp", json={"text": raw})
    assert len(r.json()["findings"]) == 5 and "SYNTHETIC_MARKER" not in r.text
    for text in ['{"x":1,"x":2}', "bad", "M" * 40000]:
        assert (await api.post("mcp", json={"text": text})).status_code == 422
    assert (
        await api.get("state", headers={"Origin": "https://example.invalid"})
    ).status_code == 403


async def test_identical_requests_have_distinct_bindings_and_atomic_replay_protection(api):
    import asyncio

    key = await setup(api)
    for _ in range(2):
        assert await run(api, key, "update") == "REQUIRE APPROVAL"
    first, second = (await api.get("state")).json()["approvals"]
    assert first["binding"] != second["binding"]

    async def approve():
        return await api.post("reviews/" + first["id"], json={"action": "approve"})

    responses = await asyncio.gather(approve(), approve())
    assert sorted(r.status_code for r in responses) == [200, 409]
    assert sum(e["kind"] == "approved" for e in (await api.get("state")).json()["events"]) == 1
