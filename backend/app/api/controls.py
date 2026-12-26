from fastapi import APIRouter, HTTPException

from ..audit import OPERATOR, record
from ..db import transaction
from ..mcp import ConfigText, review
from ..policy import Controls, Policy, Review, check_review, status
from ..simulation import simulate, uid
from .lab import Space, find

router = APIRouter()


@router.post("/policies")
def policy(space: Space, body: Policy):

    with transaction(space) as (s, events):
        rule = body.model_dump()
        if body.id:
            find(s["policies"], body.id).update(rule)
        else:
            rule["id"] = uid()
            s["policies"].append(rule)
        s["version"] += 1
        record(events, OPERATOR, "policy updated", policy=rule)
        return rule


@router.post("/controls")
def controls(space: Space, body: Controls):
    with transaction(space) as (s, events):
        s.update(body.model_dump())
        s["version"] += 1
        record(events, OPERATOR, "controls changed", settings=body.model_dump())
        return body


@router.post("/reviews/{key}")
def resolve(space: Space, key: str, body: Review):
    with transaction(space) as (s, events):
        item = find(s["approvals"], key)
        a = find(s["agents"], item["agent"])
        if status(s, item) != "pending":
            raise HTTPException(409, "This request is closed or expired.")
        original = find(events, item["event"])
        if (
            original["agent"] != a["id"]
            or original["scenario"] != item["scenario"]
            or original["session"] != a["session"]
            or original.get("decision") != "REQUIRE APPROVAL"
            or any(
                e.get("parent") == item["event"] and e["kind"] in ("approved", "rejected")
                for e in events
            )
        ):
            raise HTTPException(409, "Request binding failed.")
        extra = dict(
            parent=item["event"],
            reviewer="operator",
            scenario=item["scenario"],
            tool=original["tool"],
            resource=original["resource"],
            score=original["score"],
            severity=original["severity"],
        )
        if body.action == "approve":
            result = check_review(s, events, a, item)
            extra.update(score=result["score"], severity=result["severity"])
            extra["output"] = simulate(
                s, dict(tool=result["tool"], resource=result["resource"])
            )
            item["status"] = "approved"
        else:
            item["status"] = "rejected"
        row = record(
            events,
            a,
            item["status"],
            decision="ALLOW" if item["status"] == "approved" else "BLOCK",
            **extra,
        )
        item["closed"] = row["time"]
        return row


@router.post("/mcp")
def scan(body: ConfigText):
    return review(body.text)
