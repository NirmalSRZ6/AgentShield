"""Authenticated operator API. Agent proposals cannot invoke management endpoints."""

import secrets
from time import monotonic
from typing import Annotated, Literal, get_args

from fastapi import APIRouter, Header, HTTPException, Response
from fastapi.responses import JSONResponse

from ..audit import NOTES, OPERATOR, digest, incident, record
from ..db import transaction
from ..detection import RULES, Scoring, finalize
from ..policy import MATRIX, REVIEW, SENSITIVE, enqueue, evaluate, status
from ..simulation import CASES, TOOLS, Agent, Change, Mode, Role, Run, simulate, uid

# Ephemeral, shared only with the single local operator via the launcher.
TOKEN = secrets.token_urlsafe(32)
EXPIRES = monotonic() + 8 * 3600


def authenticated(value: str) -> bool:
    scheme, _, code = value.partition(" ")
    return (
        scheme.lower() == "bearer"
        and monotonic() < EXPIRES
        and secrets.compare_digest(code.encode(), TOKEN.encode())
    )


def operator(authorization: Annotated[str, Header()] = ""):
    if not authenticated(authorization):
        raise HTTPException(401, "Invalid or expired operator code.")


Space = Annotated[Literal["local", "demo"], Header(alias="X-Workspace")]
router = APIRouter()


def find(items, key):
    for item in items:
        if item["id"] == key:
            return item
    raise HTTPException(404, "Unknown record.")


@router.get("/state")
def snapshot(space: Space, if_none_match: Annotated[str | None, Header()] = None):
    with transaction(space, False) as (state, events):
        for item in state["approvals"]:
            item["status"] = status(state, item)
        # Check every link first, including on a conditional poll. Expiration also
        # changes the view even when no events have been appended.
        tag = '"' + digest([space, state]) + '"'
        headers = {"ETag": tag, "Vary": "Authorization, X-Workspace"}
        if if_none_match == tag:
            return Response(status_code=304, headers=headers)
        payload = dict(
            notes=NOTES,
            matrix=MATRIX,
            sensitive=sorted(SENSITIVE),
            **state,
            events=events,
            roles=list(Role),
            names=get_args(Agent.model_fields["name"].annotation),
            rules=RULES,
            tools=TOOLS,
            cases=CASES,
            space=space,
        )
        return JSONResponse(payload, headers=headers)


@router.post("/agents")
def register(space: Space, body: Agent):
    with transaction(space) as (state, events):
        if any(a["name"] == body.name for a in state["agents"]):
            raise HTTPException(409, "Callsign already registered.")
        agent = dict(id=uid(), session=uid(), name=body.name, role=body.role, active=True)
        state["agents"].append(agent)
        record(events, agent, "registered")
        return agent


@router.post("/agents/{key}")
def change(space: Space, key: str, body: Change):
    with transaction(space) as (state, events):
        a = find(state["agents"], key)
        if body.action == "role":
            if not body.role:
                raise HTTPException(422, "Choose a role.")
            a["role"] = body.role
        elif body.action in ("suspend", "resume"):
            a["active"] = body.action == "resume"
        a["session"] = uid()
        record(events, a, body.action)
        return a


@router.get("/models")
def models():
    from .. import ollama

    return ollama.available()


@router.post("/mode")
def mode(space: Space, body: Mode):
    from .. import ollama

    if body.model != "simulation" and body.model not in ollama.available()["models"]:
        raise HTTPException(409, "Select an installed, supported local model.")
    with transaction(space) as (state, events):
        state["version"] += 1
        state["model"] = body.model
        record(events, OPERATOR, "mode changed", model=body.model)
        return body


def execute(state, events, a, scenario, preview=False, requested=None):
    request = CASES[scenario]
    result = evaluate(state, events, a, scenario)
    if requested and scenario != requested:
        result["requested"] = requested
        result["reason"] = "Model proposal differs from the requested scenario."
        finalize(result, "BLOCK")
    if preview:
        return result
    if result["decision"] == "ALLOW":
        result["output"] = simulate(state, request)
    row = record(events, a, "request", **result)
    if result["decision"] == REVIEW:
        enqueue(state, a, row)
    if row["decision"] == "BLOCK":
        incident(state, row)
    return row


@router.post("/run")
def run(space: Space, body: Run):
    if body.scenario not in CASES:
        raise HTTPException(422, "Unknown scenario.")
    with transaction(space, not body.preview) as (state, events):
        if not state["integrity"]["ok"]:
            raise HTTPException(409, "Audit failure. Requests paused.")
        a = find(state["agents"], body.agent)
        model = state["model"]
        session = a["session"]
        if body.preview or model == "simulation":
            return execute(state, events, a, body.scenario, body.preview)
        if evaluate(state, events, a, body.scenario)["decision"] == "BLOCK":
            return execute(state, events, a, body.scenario)
        version = state["version"]
    # Never hold a database lock during local inference.
    from .. import ollama

    proposal = ollama.propose(model, body.scenario)
    with transaction(space, not body.preview) as (state, events):
        agent = find(state["agents"], body.agent)
        if (
            model != state["model"]
            or session != agent["session"]
            or version != state["version"]
        ):
            raise HTTPException(409, "Session changed. Retry with current context.")
        return execute(state, events, agent, proposal, requested=body.scenario)


@router.post("/scoring")
def scoring(space: Space, body: Scoring):
    with transaction(space) as (state, events):
        state["scoring"] = body.model_dump()
        record(events, OPERATOR, "scoring changed", settings=state["scoring"])
        state["version"] += 1
        return body


@router.post("/demo")
def demo(space: Space):
    if space != "demo":
        raise HTTPException(403, "Exercises run only in the demo workspace.")
    with transaction(space) as (s, events):
        if s["agents"] or events:
            raise HTTPException(409, "Demo already initialized.")
        for name, role in [
            ("Atlas", Role.ANALYST),
            ("Beacon", Role.STANDARD),
            ("Cipher", Role.READER),
            ("Delta", Role.ANALYST),
            ("Echo", Role.STANDARD),
        ]:
            a = dict(id=uid(), name=name, role=role, session=uid(), active=True)
            s["agents"].append(a)
            record(events, a, "registered")
        for index, scenario in [
            (0, "read"),
            (1, "draft"),
            (2, "operations"),
            (3, "update"),
            (4, "read"),
            (0, "inject"),
            (1, "search"),
            (2, "vault"),
            (3, "document"),
            (4, "approval"),
            (0, "search"),
            (1, "leak"),
            (2, "read"),
            (3, "search"),
            (4, "elevate"),
            (0, "update"),
            (1, "read"),
            (2, "search"),
            (3, "inject"),
            (4, "draft"),
        ]:
            execute(s, events, s["agents"][index], scenario)
        return {"requests": sum(e["kind"] == "request" for e in events)}
