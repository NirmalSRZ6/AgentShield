from typing import Literal

from fastapi import APIRouter, HTTPException, Response

from ..audit import NOTES, OPERATOR, incident, record, timeline
from ..db import transaction
from ..reports import Period, render, report
from ..simulation import Input
from .lab import Space, find

router = APIRouter()


class Update(Input):
    status: Literal["Open", "Investigating", "Resolved"]
    note: str = ""


@router.get("/verify")
def check(space: Space):
    with transaction(space, False) as (s, _):
        return s["integrity"]


@router.post("/incidents/open/{key}")
def create(space: Space, key: str):
    with transaction(space) as (s, events):
        row = find(events, key)
        if row["kind"] != "request" or any(key in i["events"] for i in s["incidents"]):
            raise HTTPException(409, "Choose a request with no existing case.")
        item = incident(s, row)
        record(events, OPERATOR, "incident opened", incident=item["id"], parent=key)
        return item


@router.post("/incidents/{key}")
def update(space: Space, key: str, body: Update):
    if body.note and body.note not in NOTES:
        raise HTTPException(422, "Choose a safe investigation note.")
    with transaction(space) as (s, events):
        item = find(s["incidents"], key)
        if body.status == "Resolved" and not body.note:
            raise HTTPException(422, "Choose a resolution note.")
        row = record(
            events, OPERATOR, "investigation", incident=key, status=body.status, note=body.note
        )
        item["status"] = body.status
        item["resolved"] = row["time"] if body.status == "Resolved" else None
        if body.note:
            item["notes"].append(dict(time=row["time"], text=body.note))
        return item


@router.get("/incidents/{key}/replay")
def replay(space: Space, key: str):
    with transaction(space, False) as (s, events):
        if not s["integrity"]["ok"]:
            raise HTTPException(409, "Cannot replay unverified events.")
        return timeline(events, find(s["incidents"], key))


@router.post("/reports/{fmt}")
def reports(space: Space, fmt: Literal["preview", "json", "csv", "pdf"], body: Period):
    with transaction(space, False) as (s, events):
        if not s["integrity"]["ok"] and fmt != "preview":
            raise HTTPException(409, "Cannot export unverified activity.")
        if body.head and body.head != s["head"]:
            raise HTTPException(409, "Activity changed. Preview the report again.")
        data = report(space, s, events, body)
    if fmt == "preview":
        return data
    raw, media = render(data, fmt)
    return Response(
        raw,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="agentshield-{space}.{fmt}"'},
    )
