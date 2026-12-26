"""Single-worker public training console. No operator router or persistent data."""

import asyncio
import json
import os
import re
import secrets
import sqlite3
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from time import monotonic

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import db
from app.api import controls, health, investigations, lab
from app.limits import Budget
from app.mcp import review
from app.simulation import CASES, Input, Run

ASSETS = Path(__file__).resolve().parents[1] / "frontend" / "dist-public"
HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; "
        "frame-ancestors 'none'; form-action 'none'"
    ),
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
    "Strict-Transport-Security": "max-age=31536000",
}
TTL = 15 * 60
MAX_SESSIONS = 32
MAX_BODY = 4096


@dataclass
class Visitor:
    connection: sqlite3.Connection
    deadline: float
    requests: Budget = field(default_factory=lambda: Budget(90))
    reports: Budget = field(default_factory=lambda: Budget(8))
    busy: bool = False


class Pool:
    """Admission, expiry and busy flags run on one event loop, before yielding."""

    def __init__(self):
        self.visitors: dict[str, Visitor] = {}
        self.total = Budget(600)
        self.starts = Budget(12)
        self.exports = Budget(45)

    def discard(self, key):
        self.visitors.pop(key).connection.close()

    def expire(self):
        for key, guest in list(self.visitors.items()):
            if not guest.busy and monotonic() >= guest.deadline:
                self.discard(key)

    async def sweep(self):
        while True:
            await asyncio.sleep(30)
            self.expire()


def error(code, detail):
    headers = {"Retry-After": "60"} if code == 429 else {}
    return JSONResponse({"detail": detail}, status_code=code, headers=headers)


def limited():
    return error(429, "Demo capacity reached. Retry in a minute.")


async def check_body(request):
    headers = request.headers
    length = headers.get("content-length", "")
    if (
        "transfer-encoding" in headers
        or not re.fullmatch(r"[0-9]{1,5}", length)
        or int(length) > MAX_BODY
    ):
        return error(413, "A bounded request is required.")
    if headers.get("content-type", "").split(";")[0].lower() != "application/json":
        return error(415, "Use JSON.")
    try:
        raw = await asyncio.wait_for(request.body(), timeout=5)
        if len(raw) != int(length) or not isinstance(json.loads(raw), dict):
            raise ValueError
    except (ValueError, TimeoutError, RecursionError):
        return error(400, "Invalid request.")


async def guard(request, call_next, pool, host):
    h = request.headers
    path = request.scope["path"]
    if h.getlist("host") != [host]:
        return error(400, "Unknown host.")
    if request.method not in {"GET", "POST"}:
        return error(405, "Unsupported method.")
    if not path.startswith("/api/") or path.startswith("/api/health/"):
        return await call_next(request)
    if not pool.total.admit():
        return limited()
    if any(
        len(h.getlist(k)) > 1
        for k in ("origin", "authorization", "content-type", "content-length", "x-workspace")
    ):
        return error(400, "Ambiguous request.")
    if h.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
        return error(403, "Same origin required.")
    if request.method == "POST" or "origin" in h:
        if h.get("origin") != "https://" + host:
            return error(403, "Same origin required.")
    if request.method == "POST":
        issue = await check_body(request)
        if issue is not None:
            return issue
    pool.expire()
    if path == "/api/session":
        return await call_next(request)
    if h.get("x-workspace") != "demo":
        return error(403, "Simulation only.")
    auth = h.get("authorization", "")
    key = auth.removeprefix("Bearer ")
    visitor = pool.visitors.get(key) if auth.startswith("Bearer ") else None
    if not visitor or monotonic() >= visitor.deadline:
        return error(401, "Start a fresh demo session.")
    if not visitor.requests.admit():
        return limited()
    if path.startswith("/api/lab/reports/") and (
        not visitor.reports.admit() or not pool.exports.admit()
    ):
        return limited()
    if visitor.busy:
        return error(409, "Another action is in progress. Try again.")
    visitor.busy = True
    context = db.VISITOR_DB.set(visitor.connection)
    try:
        return await call_next(request)
    finally:
        db.VISITOR_DB.reset(context)
        visitor.busy = False


def simulation(space: lab.Space, body: Run):
    if body.scenario not in CASES:
        raise HTTPException(422, "Unknown scenario.")
    with db.transaction(space, not body.preview) as (state, events):
        if not state["integrity"]["ok"]:
            raise HTTPException(409, "Integrity failure.")
        agent = lab.find(state["agents"], body.agent)
        return lab.execute(state, events, agent, body.scenario, body.preview)


def sample_review(body: Input):
    return review(
        json.dumps(
            {
                "mcpServers": {
                    "training": {
                        "permissions": ["*"],
                        "allowedTools": ["read_document", "update_record"],
                        "requireApproval": False,
                    }
                }
            }
        )
    )


def create_app(host: str, assets=ASSETS):
    if not re.fullmatch(r"[a-z0-9-]+\.onrender\.com", host):
        raise ValueError("Expected the assigned Render hostname.")
    pool = Pool()

    @asynccontextmanager
    async def lifespan(app):
        cleaner = asyncio.create_task(pool.sweep())
        try:
            yield
        finally:
            cleaner.cancel()
            await asyncio.gather(cleaner, return_exceptions=True)
            for key in list(pool.visitors):
                pool.discard(key)

    app = FastAPI(
        debug=False,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        redirect_slashes=False,
        lifespan=lifespan,
    )
    app.state.pool = pool
    app.include_router(health.router)

    @app.middleware("http")
    async def protect(request: Request, call_next):
        try:
            response = await guard(request, call_next, pool, host)
        except Exception:
            response = error(500, "Demo unavailable. Please retry.")
        response.headers.update(HEADERS)
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return error(422, "Invalid simulation input.")

    @app.post("/api/session")
    async def start(body: Input):
        if len(pool.visitors) >= MAX_SESSIONS or not pool.starts.admit():
            return limited()
        key = secrets.token_urlsafe(32)
        conn = sqlite3.connect(":memory:", check_same_thread=False)
        token = db.VISITOR_DB.set(conn)
        try:
            lab.demo("demo")
        except Exception:
            conn.close()
            raise
        finally:
            db.VISITOR_DB.reset(token)
        pool.visitors[key] = Visitor(conn, monotonic() + TTL)
        return {"token": key}

    @app.post("/api/lab/end")
    async def end(request: Request, body: Input):
        pool.discard(request.headers["authorization"].removeprefix("Bearer "))
        return {"ended": True}

    # Only these handler functions are shared. No operator router is mounted.
    for path, endpoint in {
        "state": lab.snapshot,
        "verify": investigations.check,
        "incidents/{key}/replay": investigations.replay,
    }.items():
        app.add_api_route("/api/lab/" + path, endpoint, methods=["GET"])
    for path, endpoint in {
        "run": simulation,
        "agents": lab.register,
        "agents/{key}": lab.change,
        "policies": controls.policy,
        "controls": controls.controls,
        "scoring": lab.scoring,
        "reviews/{key}": controls.resolve,
        "incidents/open/{key}": investigations.create,
        "incidents/{key}": investigations.update,
        "mcp": sample_review,
        "reports/{fmt}": investigations.reports,
    }.items():
        app.add_api_route("/api/lab/" + path, endpoint, methods=["POST"])

    if assets is not None:
        app.mount("/assets", StaticFiles(directory=assets / "assets"), name="assets")

        @app.get("/")
        def home():
            return FileResponse(assets / "index.html")

        @app.get("/shield.svg")
        def shield():
            return FileResponse(assets / "shield.svg")

    return app


if __name__ == "__main__":
    if os.environ.get("AGENTSHIELD_PUBLIC") != "1":
        raise SystemExit("Public simulation configuration required.")
    uvicorn.run(
        create_app(os.environ["RENDER_EXTERNAL_HOSTNAME"]),
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "10000")),
        workers=1,
        proxy_headers=False,
        limit_concurrency=24,
        timeout_keep_alive=5,
        server_header=False,
        access_log=False,
        ws="none",
    )
