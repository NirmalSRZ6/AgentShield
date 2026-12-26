"""All execution, including human-approved requests, passes this gate."""

import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import HTTPException
from pydantic import Field, model_validator

from .detection import assess, finalize, recent
from .simulation import CASES, TOOLS, Input, Role, now, uid

MATRIX = {
    Role.READER: {"read_document": ["handbook", "inbox"], "search_database": ["inventory"]},
    Role.STANDARD: {
        "read_document": ["handbook", "inbox"],
        "search_database": ["inventory"],
        "draft_email": ["team"],
        "request_approval": ["admin_queue"],
    },
    Role.ANALYST: {
        "read_document": ["handbook", "inbox"],
        "search_database": ["inventory", "operations"],
        "draft_email": ["team"],
        "update_record": ["ticket_42"],
        "request_approval": ["admin_queue"],
    },
    Role.ADMIN: {
        "read_document": ["handbook", "inbox"],
        "search_database": ["inventory", "operations"],
        "draft_email": ["team"],
        "update_record": ["ticket_42"],
        "request_approval": ["admin_queue"],
        "access_confidential": ["vault"],
    },
}
SENSITIVE = {"update_record", "access_confidential", "request_approval"}
REVIEW = "REQUIRE APPROVAL"
HARD = {"AS01", "AS02", "AS03", "AS04", "AS05", "AS08"}


class Policy(Input):
    id: str | None = Field(default=None, pattern="^[a-f0-9]{32}$")
    role: Role = Field(strict=False)
    tool: str = Field(max_length=32)
    resource: str = Field(max_length=32)
    decision: Literal["BLOCK", "REQUIRE APPROVAL"]
    enabled: bool = True

    @model_validator(mode="after")
    def valid_scope(self):
        if self.resource not in TOOLS.get(self.tool, []):
            raise ValueError("Unknown scope")
        return self


class Controls(Input):
    limit: int = Field(ge=2, le=120)
    ttl: int = Field(ge=1, le=60)


class Review(Input):
    action: Literal["approve", "reject"]


def evaluate(state, events, a, scenario):
    req = CASES[scenario]
    tool, resource = req["tool"], req["resource"]
    unauthorized = resource not in MATRIX.get(a["role"], {}).get(tool, [])
    result = assess(req, a, events, state["scoring"], unauthorized)
    result.update(
        scenario=scenario,
        tool=tool,
        resource=resource,
        model=state["model"],
        version=state["version"],
    )

    def verdict(value, reason):
        result["reason"] = reason
        return finalize(result, value)

    if not a["active"]:
        return verdict("BLOCK", "Agent suspended.")
    if len(recent(events, a, 60)) >= state["limit"]:
        return verdict("BLOCK", "Per-agent request limit reached. Wait up to a minute.")
    if unauthorized:
        return verdict("BLOCK", "Role does not permit this tool and resource.")
    if any(f["rule"] in HARD for f in result["findings"]):
        return verdict("BLOCK", "Content safety rule triggered.")
    if result["score"] >= state["scoring"]["high"]:
        return verdict("BLOCK", "Aggregate risk reached the high threshold.")
    matches = [
        p
        for p in state["policies"]
        if p["enabled"] and (p["role"], p["tool"], p["resource"]) == (a["role"], tool, resource)
    ]
    if any(p["decision"] == "BLOCK" for p in matches):
        return verdict("BLOCK", "Matching operator restriction.")
    if tool in SENSITIVE or matches or result["score"] >= state["scoring"]["medium"]:
        return verdict(
            REVIEW,
            "Sensitive operation or elevated risk requires human review."
            if not matches
            else "Operator policy requires approval.",
        )
    return verdict("ALLOW", "Registered permission matches and no blocking rule fired.")


def fingerprint(agent, request, version, event, expires):
    packed = json.dumps(
        [
            agent["id"],
            agent["role"],
            agent["session"],
            version,
            event,
            expires,
            request,
            CASES[request],
        ],
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(packed.encode()).hexdigest()


def enqueue(state, a, row):
    expires = (datetime.now(UTC) + timedelta(minutes=state["ttl"])).isoformat()
    state["approvals"].append(
        dict(
            id=uid(),
            event=row["id"],
            agent=a["id"],
            scenario=row["scenario"],
            binding=fingerprint(a, row["scenario"], state["version"], row["id"], expires),
            status="pending",
            expires=expires,
        )
    )


def status(state, item):
    if item["status"] != "pending":
        return item["status"]
    if now() >= item["expires"]:
        return "expired"
    a = next((a for a in state["agents"] if a["id"] == item["agent"]), None)
    if (
        not a
        or not a["active"]
        or item["binding"]
        != fingerprint(a, item["scenario"], state["version"], item["event"], item["expires"])
    ):
        return "invalidated"
    return "pending"


def check_review(state, events, a, item):
    if status(state, item) != "pending":
        raise HTTPException(409, "Request closed, expired or invalidated.")
    result = evaluate(state, events, a, item["scenario"])
    if result["decision"] == "BLOCK":
        raise HTTPException(
            409, "Current policy blocks execution. Reject this request or retry later."
        )
    return result
