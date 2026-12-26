"""One small workspace snapshot and ordered event stream per SQLite database."""

import json
import os
import sqlite3
from contextlib import closing, contextmanager, nullcontext
from contextvars import ContextVar
from pathlib import Path

from fastapi import HTTPException

from .audit import GENESIS, digest, verify
from .detection import Scoring

# Keep runtime records out of OneDrive-backed Desktop checkouts on Windows.
DEFAULT_DATA = (
    Path(os.environ["LOCALAPPDATA"]) / "AgentShield" / "data"
    if os.name == "nt" and "LOCALAPPDATA" in os.environ
    else Path(__file__).resolve().parents[2] / "data"
)
ROOT = Path(os.environ.get("AGENTSHIELD_DATA", DEFAULT_DATA))
VISITOR_DB: ContextVar[sqlite3.Connection | None] = ContextVar("visitor_db", default=None)


def initial():
    return dict(
        head=GENESIS,
        scoring=Scoring().model_dump(),
        agents=[],
        model="simulation",
        ticket="Open",
        approvals=[],
        incidents=[],
        policies=[],
        version=1,
        ttl=10,
        limit=20,
    )


def projection(state):
    """Bind persisted permissions, queue and incident state to the last committed event."""
    return digest({k: v for k, v in state.items() if k not in ("head", "integrity")})


def read_state(row, events):
    try:
        state = json.loads(row[0]) if row else initial()
        if not events and state != initial():
            raise ValueError("Workspace changes require an audit event")
        integrity = verify(events, state["head"])
        if integrity["ok"] and events and "projection" in events[-1]:
            if events[-1]["projection"] != projection(state):
                raise ValueError("Workspace checksum mismatch")
        if integrity["ok"]:
            state["integrity"] = integrity
            return state
    except (ValueError, TypeError, KeyError, RecursionError):
        integrity = dict(ok=False, position=len(events) + 1, count=len(events), head=GENESIS)
    # Do not serialize any unverified projections back to the browser.
    return dict(**initial(), integrity=integrity)


@contextmanager
def transaction(space, write=True):
    if space not in ("demo", "local"):
        raise ValueError("Invalid workspace")
    visitor = VISITOR_DB.get()
    if visitor is not None:
        if space != "demo":
            raise HTTPException(403, "Simulation only.")
        source = nullcontext(visitor)
    elif os.getenv("AGENTSHIELD_PUBLIC") == "1":
        raise HTTPException(403, "Missing visitor session.")
    else:
        ROOT.mkdir(exist_ok=True, parents=True)
        source = closing(sqlite3.connect(ROOT / f"{space}.sqlite3", timeout=5))
    with source as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS workspace(id INTEGER PRIMARY KEY, body TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, body TEXT)")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        row = db.execute("SELECT body FROM workspace WHERE id=1").fetchone()
        events = []
        for entry in db.execute("SELECT body FROM events ORDER BY seq"):
            try:
                events.append(json.loads(entry[0]))
            except (ValueError, TypeError, RecursionError):
                events.append(None)
        state = read_state(row, events)
        if not state["integrity"]["ok"]:
            if write:
                raise HTTPException(409, "Audit integrity failure. Writes stopped.")
            events = []
        length = len(events)
        if visitor is not None and state["model"] != "simulation":
            raise HTTPException(403, "Simulation only.")
        yield state, events
        if write:
            if visitor is not None and len(events) > 100:
                raise HTTPException(409, "Exercise complete. Start a new demo.")
            state.pop("integrity")
            if len(events) > length:
                last = events[-1]
                last["projection"] = projection(state)
                last["hash"] = digest({k: v for k, v in last.items() if k != "hash"})
            state["head"] = events[-1]["hash"] if events else GENESIS
            serialized = json.dumps(state)
            if row and row[0] == serialized and len(events) == length:
                return
            db.execute("INSERT OR REPLACE INTO workspace VALUES(1,?)", (serialized,))
            db.executemany(
                "INSERT INTO events(body) VALUES(?)",
                [(json.dumps(e),) for e in events[length:]],
            )
