"""Canonical, append-only audit events and session-correlated investigations."""

import hashlib
import json

from .detection import redact
from .simulation import now, uid

GENESIS = "0" * 64
OPERATOR = {"id": "operator", "name": "Operator", "session": "control", "role": "Operator"}
NOTES = [
    "Reviewed role and resource access",
    "Confirmed synthetic exercise",
    "Escalated for review",
    "Inspected related events",
    "Restricted agent permissions",
    "Validated remediation",
    "False positive after review",
    "Suspended affected agent",
    "Reviewed approval binding",
]
LEVELS = ["Low", "Medium", "High", "Critical"]


def digest(event):
    canonical = json.dumps(
        event, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def record(events, agent, kind, **fields):
    if "output" in fields:
        fields["output"] = redact(fields["output"])
    row = dict(
        id=uid(),
        time=now(),
        agent=agent["id"],
        name=agent["name"],
        session=agent["session"],
        role=agent["role"],
        kind=kind,
        **fields,
    )
    row["previous"] = events[-1]["hash"] if events else GENESIS
    row["hash"] = digest(row)
    events.append(row)
    return row


def verify(events, head):
    last = GENESIS
    for i, event in enumerate(events, 1):
        try:
            valid = (
                isinstance(event, dict)
                and event.get("previous") == last
                and event.get("hash") == digest({k: v for k, v in event.items() if k != "hash"})
            )
        except (ValueError, TypeError, RecursionError):
            valid = False
        if not valid:
            return dict(ok=False, position=i, count=len(events), head=last)
        last = event["hash"]
    return dict(
        ok=last == head,
        position=None if last == head else len(events) + 1,
        count=len(events),
        head=last,
    )


def incident(s, row):
    open_case = next(
        (
            i
            for i in s["incidents"]
            if i["session"] == row["session"] and i["status"] != "Resolved"
        ),
        None,
    )
    if not open_case:
        open_case = dict(
            id=uid(),
            session=row["session"],
            agent=row["agent"],
            name=row["name"],
            created=row["time"],
            severity=row["severity"],
            status="Open",
            resolved=None,
            events=[],
            notes=[],
        )
        s["incidents"].append(open_case)
    if LEVELS.index(row["severity"]) > LEVELS.index(open_case["severity"]):
        open_case["severity"] = row["severity"]
    open_case["events"].append(row["id"])
    return open_case


def timeline(events, item):
    linked = set(item["events"])
    return [
        e
        for e in events
        if e["id"] in linked or e.get("incident") == item["id"] or e.get("parent") in linked
    ]
