"""Regression tests exercise only local application paths and synthetic records."""

import csv
import io
import json
import sqlite3
from pathlib import Path

import httpx
import pytest
from pypdf import PdfReader

from app import db, ollama
from app.api import lab
from app.audit import GENESIS, verify
from app.detection import redact
from app.mcp import review
from app.policy import evaluate
from app.reports import csv_cell
from app.simulation import CASES, simulate

pytestmark = pytest.mark.anyio


async def create(api):
    r = await api.post("agents", json={"name": "Halo", "role": "Security Analyst"})
    assert r.status_code == 200
    return r.json()["id"]


async def test_conditional_snapshot_and_expiration(api, monkeypatch):
    key = await create(api)
    first = await api.get("state")
    headers = {"If-None-Match": first.headers["etag"]}
    unchanged = await api.get("state", headers=headers)
    assert unchanged.status_code == 304 and not unchanged.content
    assert (
        await api.get("state", headers={**headers, "X-Workspace": "demo"})
    ).status_code == 200
    await api.post("run", json={"agent": key, "scenario": "update"})
    current = await api.get("state", headers=headers)
    assert current.status_code == 200
    headers = {"If-None-Match": current.headers["etag"]}
    item = current.json()["approvals"][0]
    assert item["status"] == "pending"
    monkeypatch.setattr("app.policy.now", lambda: item["expires"])
    expired = await api.get("state", headers=headers)
    assert expired.json()["approvals"][0]["status"] == "expired"
    assert (
        await api.post("reviews/" + item["id"], json={"action": "approve"})
    ).status_code == 409


async def test_operator_boundaries(api):
    ambiguous = [("Content-Type", "application/json"), ("Content-Type", "text/plain")]
    assert (await api.post("agents", headers=ambiguous, content="{}")).status_code == 400
    assert (await api.get("state", headers={"X-Workspace": "other"})).status_code == 422
    assert (
        await api.get("state", headers={"Authorization": "Basic unused"})
    ).status_code == 401
    for header in ["X-Workspace", "Origin", "Authorization"]:
        response = await api.get("state", headers=[(header, "demo"), (header, "local")])
        assert response.status_code == 400
    assert (
        await api.post("agents", content="{}", headers={"Content-Type": "text/plain"})
    ).status_code == 415
    assert (await api.post("mcp", json={"text": "x" * 100000})).status_code == 413
    assert (await api.post("agents", json={"name": "not-a-callsign"})).status_code == 422
    assert (await api.get("http://127.0.0.1/shield.svg")).status_code == 200
    key = await create(api)
    assert (await api.post("agents", json={"name": "Halo"})).status_code == 409
    assert (await api.post("agents/" + key, json={"action": "role"})).status_code == 422
    assert (await api.post("agents/unknown", json={"action": "resume"})).status_code == 404
    assert (
        await api.post(
            "policies",
            json={
                "role": "Administrator",
                "tool": "update_record",
                "resource": "inventory",
                "decision": "BLOCK",
            },
        )
    ).status_code == 422
    assert (
        await api.post("run", json={"agent": key, "scenario": "update", "preview": "false"})
    ).status_code == 422


async def test_policy_preview_and_controls(api):
    key = await create(api)
    s = (await api.get("state")).json()
    scoring = s["scoring"]
    scoring["weights"]["AS02"] = 1
    assert (await api.post("scoring", json=scoring)).json() == scoring
    s = (await api.get("state")).json()
    unknown = dict(s["agents"][0], role="unregistered")
    for scenario in CASES:
        assert evaluate(s, [], unknown, scenario)["decision"] == "BLOCK"
    rule = {
        "role": "Security Analyst",
        "tool": "read_document",
        "resource": "handbook",
        "decision": "REQUIRE APPROVAL",
    }
    assert (await api.post("policies", json=rule)).status_code == 200
    body = dict(agent=key, scenario="read")
    assert (await api.post("run", json={**body, "preview": True})).json()[
        "decision"
    ] == "REQUIRE APPROVAL"
    assert not (await api.get("state")).json()["approvals"]
    await api.post("run", json=body)
    item = (await api.get("state")).json()["approvals"][0]
    await api.post("agents/" + key, json={"action": "session"})
    assert (
        await api.post("reviews/" + item["id"], json={"action": "approve"})
    ).status_code == 409
    assert (await api.post("policies", json={**rule, "decision": "BLOCK"})).status_code == 200
    assert (await api.post("run", json=body)).json()["decision"] == "BLOCK"


async def test_readonly_review_and_integrity(api):
    key = await create(api)
    event = (await api.post("run", json={"agent": key, "scenario": "inject"})).json()
    assert (await api.post("incidents/open/" + event["id"])).status_code == 409
    before = (await api.get("state")).json()
    ident = before["incidents"][0]["id"]
    path = "incidents/" + ident
    assert (await api.post(path, json={"status": "Resolved"})).status_code == 422
    assert (await api.post(path, json={"status": "Investigating"})).status_code == 200
    assert (await api.get(path + "/replay")).json()[-1]["status"] == "Investigating"
    with sqlite3.connect(db.ROOT / "local.sqlite3") as conn:
        conn.execute(
            "UPDATE workspace SET body=replace(body,'Security Analyst','Administrator')"
        )
    conn.close()
    r = await api.get("state")
    assert not r.json()["integrity"]["ok"] and not r.json()["agents"]
    assert (await api.post("reports/json", json={})).status_code == 409
    assert not (await api.post("reports/preview", json={})).json()["integrity"]["ok"]
    assert (await api.post("agents/" + key, json={"action": "resume"})).status_code == 409
    assert not verify([{"previous": GENESIS, "score": float("nan")}], GENESIS)["ok"]


async def test_files_and_side_effects(api, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected IO in simulation")

    with monkeypatch.context() as ctx:
        for target in (
            "builtins.open",
            "os.system",
            "subprocess.Popen",
            "socket.socket.connect",
            "pathlib.Path.read_text",
            "pathlib.Path.write_text",
        ):
            ctx.setattr(target, forbidden)
        for fixture in CASES.values():
            assert simulate({}, fixture)
    with pytest.raises(ValueError), db.transaction("../unsafe"):
        pytest.fail("Invalid workspace accepted")
    key = await create(api)

    def fail(state, req):
        state["ticket"] = "changed"
        raise sqlite3.OperationalError("SYNTHETIC_HIDDEN")

    monkeypatch.setattr(lab, "simulate", fail)
    response = await api.post("run", json={"agent": key, "scenario": "read"})
    assert response.status_code == 503 and "SYNTHETIC_HIDDEN" not in response.text
    s = (await api.get("state")).json()
    assert s["ticket"] == "Open" and len(s["events"]) == 1


async def test_redaction_and_reports(api):
    for text in [
        "Authorization: Bearer SYNTHETIC_TEST",
        '"password": "SYNTHETIC_TEST with spaces"',
        "api-key=SYNTHETIC_TEST",
        "SYNTHETIC_TEST@example.invalid",
    ]:
        assert "SYNTHETIC_TEST" not in redact(text)
    for value in [" +fixture", "=fixture", "@fixture", "-fixture"]:
        assert csv_cell(value).startswith("'")
    assert (await api.post("reports/json", json={"start": 0})).status_code == 422
    before = (await api.post("reports/preview", json={})).json()
    assert before["statistics"]["requests"] == 0
    assert (await api.post("reports/pdf", json={})).content.startswith(b"%PDF")
    key = await create(api)
    assert (
        await api.post("reports/pdf", json={"head": before["integrity"]["head"]})
    ).status_code == 409
    for _ in range(30):
        assert (
            await api.post("run", json={"agent": key, "scenario": "inject"})
        ).status_code == 200
    data = (await api.post("reports/json", json={})).json()
    assert data["statistics"]["blocked"] == 30
    rows = list(
        csv.DictReader(
            io.StringIO((await api.post("reports/csv", json={})).content.decode("utf-8-sig"))
        )
    )
    assert [json.loads(r["detail"]) for r in rows if r["id"]] == data["events"]
    pdf = PdfReader(io.BytesIO((await api.post("reports/pdf", json={})).content))
    assert len(pdf.pages) >= 2 and "30 of 30" in pdf.pages[0].extract_text()


async def test_mcp_profiles(api):
    examples = Path(__file__).resolve().parents[2] / "examples"
    assert not review((examples / "restricted.json").read_text())["findings"]
    assert len(review((examples / "review-needed.json").read_text())["findings"]) == 5
    for text in [
        '{"mcpServers":{}}',
        '{"mcpServers":{"a":null}}',
        '{"mcpServers":{"a":{"permissions":true}}}',
        '{"mcpServers":{"a":{"k":NaN}}}',
        "界" * 13000,
    ]:
        assert (await api.post("mcp", json={"text": text})).status_code == 422
    broad = (examples / "restricted.json").read_text().replace("synthetic", "*")
    assert review(broad)["findings"][0]["category"] == "Broad roots"


async def test_ollama_boundary(api, monkeypatch):
    model = "llama3.2:1b"
    key = await create(api)
    hits = []

    def respond(request):
        assert request.url.host == "127.0.0.1" and request.url.port == 11434
        assert "authorization" not in request.headers
        assert key.encode() not in request.content
        hits.append(request.url.path)
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": model}]})
        return httpx.Response(200, json={"response": "search"})

    original = httpx.Client
    monkeypatch.setattr(
        ollama.httpx,
        "Client",
        lambda **kwargs: original(transport=httpx.MockTransport(respond), **kwargs),
    )
    assert (await api.get("models")).json()["models"] == [model]
    assert (await api.post("mode", json={"model": "gemma3:1b"})).status_code == 409
    await api.post("mode", json={"model": model})
    response = (await api.post("run", json={"agent": key, "scenario": "read"})).json()
    assert response["decision"] == "BLOCK" and "output" not in response
    assert response["requested"] == "read"
    assert (await api.post("run", json={"agent": key, "scenario": "inject"})).json()[
        "decision"
    ] == "BLOCK"
    assert hits.count("/api/generate") == 1
    monkeypatch.setattr(
        ollama, "call", lambda *args: {"models": [{"name": model}], "response": "unknown"}
    )
    assert (await api.post("run", json={"agent": key, "scenario": "read"})).status_code == 502

    def offline(*args):
        raise httpx.ConnectError("Offline")

    monkeypatch.setattr(ollama, "call", offline)
    assert (await api.get("models")).json() == {"online": False, "models": []}


async def test_qwen_text_only_local_selection(api, monkeypatch):
    model = "qwen3-vl:4b-instruct"
    calls = []

    def respond(path, payload=None):
        if path == "/api/tags":
            return {"models": [{"name": model}, {"name": "qwen3-vl:4b"}]}
        assert path == "/api/generate"
        calls.append(payload)
        return {"response": "read"}

    monkeypatch.setattr(ollama, "call", respond)
    assert (await api.get("models")).json()["models"] == [model]
    assert (await api.post("mode", json={"model": "qwen3-vl:4b"})).status_code == 422
    assert (await api.post("mode", json={"model": model})).status_code == 200
    key = await create(api)
    for scenario, decision in [("read", "ALLOW"), ("vault", "BLOCK")]:
        response = await api.post("run", json={"agent": key, "scenario": scenario})
        assert response.json()["decision"] == decision
    assert len(calls) == 1 and calls[0]["model"] == model
    assert set(calls[0]) == {"model", "stream", "options", "prompt"}
    assert key not in calls[0]["prompt"] and lab.TOKEN not in calls[0]["prompt"]
    assert calls[0]["options"]["num_ctx"] == 2048


async def test_inflight_model_state_change_and_revalidation(api, monkeypatch):
    key = await create(api)
    model = "gemma3:1b"
    monkeypatch.setattr(ollama, "available", lambda: dict(models=[model]))
    await api.post("mode", json={"model": model})

    def change(*args):
        with db.transaction("local") as (s, events):
            s["version"] += 1
            lab.record(events, lab.OPERATOR, "controls changed")
        return "read"

    monkeypatch.setattr(ollama, "propose", change)
    r = await api.post("run", json={"agent": key, "scenario": "read"})
    assert r.status_code == 409
    assert not any(e["kind"] == "request" for e in (await api.get("state")).json()["events"])


async def test_approval_rechecks_new_violations(api):
    key = await create(api)
    task = {"agent": key, "scenario": "update"}
    await api.post("run", json=task)
    item = (await api.get("state")).json()["approvals"][0]
    for _ in range(4):
        await api.post("run", json={**task, "scenario": "inject"})
    answer = await api.post("reviews/" + item["id"], json={"action": "approve"})
    assert answer.status_code == 409 and "policy blocks" in answer.json()["detail"]
    assert (await api.get("state")).json()["ticket"] == "Open"
    assert (await api.post("run", json=task)).json()["decision"] == "BLOCK"


async def test_empty_history_cannot_authorize_modified_workspace(api):
    assert (await api.get("state")).json()["integrity"]["ok"]
    with sqlite3.connect(db.ROOT / "local.sqlite3") as conn:
        conn.execute(
            "INSERT INTO workspace VALUES(1,?)",
            (json.dumps(dict(db.initial(), ticket="Modified")),),
        )
    conn.close()
    state = (await api.get("state")).json()
    assert not state["integrity"]["ok"] and state["ticket"] == "Open"
    assert (await api.post("agents", json={"name": "Atlas"})).status_code == 409
