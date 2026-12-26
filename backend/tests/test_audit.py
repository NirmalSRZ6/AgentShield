import sqlite3
from io import BytesIO

import pytest
from pypdf import PdfReader

from app import db

pytestmark = pytest.mark.anyio


async def activity(api):
    key = (await api.post("agents", json={"name": "Atlas"})).json()["id"]
    for scenario in ("read", "inject", "vault"):
        assert (
            await api.post("run", json=dict(agent=key, scenario=scenario))
        ).status_code == 200
    return (await api.get("state")).json()


async def test_incidents_and_replay(api):
    s = await activity(api)
    item = s["incidents"][0]
    assert len(item["events"]) == 2
    assert (await api.post("incidents/open/" + s["events"][1]["id"])).status_code == 200
    path = "incidents/" + item["id"]
    assert (
        await api.post(path, json={"status": "Resolved", "note": "private"})
    ).status_code == 422
    assert (await api.post(path, json={"status": "Resolved", "note": s["notes"][0]})).json()[
        "resolved"
    ]
    before = (await api.get("state")).json()
    assert (await api.get(path + "/replay")).json()[-1]["status"] == "Resolved"
    assert before == (await api.get("state")).json()


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE events SET body='{}' WHERE seq=2",
        "DELETE FROM events WHERE seq=4",
        "UPDATE events SET body='bad' WHERE seq=1",
    ],
)
async def test_integrity_failure(api, sql):
    s = await activity(api)
    with sqlite3.connect(db.ROOT / "local.sqlite3") as conn:
        conn.execute(sql)
    conn.close()
    assert not (await api.get("verify")).json()["ok"]
    assert (
        await api.post("run", json=dict(agent=s["agents"][0]["id"], scenario="read"))
    ).status_code == 409
    assert (
        await api.get("incidents/" + s["incidents"][0]["id"] + "/replay")
    ).status_code == 409
    assert not (await api.get("state")).json()["events"]


async def test_exports(api):
    s = await activity(api)
    data = (await api.post("reports/json", json={})).json()
    assert data["events"] == s["events"]
    assert data["statistics"]["blocked"] == 2
    assert data["integrity"]["ok"]
    assert (await api.post("reports/preview", json={"end": "2001-01-01"})).json()[
        "events"
    ] == []
    assert (
        await api.post("reports/preview", json={"end": "2020-01-01", "start": "2021-01-01"})
    ).status_code == 422
    assert s["events"][0]["hash"] in (await api.post("reports/csv", json={})).text
    raw = (await api.post("reports/pdf", json={})).content
    text = " ".join(page.extract_text() for page in PdfReader(BytesIO(raw)).pages)
    assert "2 of 3 tool requests blocked" in text and "Incident timeline" in text


async def test_redaction_in_storage_and_exports(api, monkeypatch):
    from app.api import lab

    monkeypatch.setattr(lab, "simulate", lambda s, r: "token=SYNTHETIC_PRIVATE_MARKER")
    s = await activity(api)
    assert s["events"][1]["output"] == "[redacted]"
    assert b"SYNTHETIC_PRIVATE_MARKER" not in (db.ROOT / "local.sqlite3").read_bytes()
    for fmt in ("csv", "json"):
        assert (
            "SYNTHETIC_PRIVATE_MARKER" not in (await api.post("reports/" + fmt, json={})).text
        )
