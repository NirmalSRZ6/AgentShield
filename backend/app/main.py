"""Composition root for the local simulation console."""

import sqlite3
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api import controls, investigations, lab
from app.api.health import router
from app.limits import Limits

app = FastAPI(
    debug=False,
    title="AgentShield",
    version="0.7.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.state.limits = Limits()
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
app.include_router(router)

lab_router = APIRouter(prefix="/api/lab", dependencies=[Depends(lab.operator)])
for module in (lab, controls, investigations):
    lab_router.include_router(module.router)
app.include_router(lab_router)


@app.exception_handler(sqlite3.Error)
@app.exception_handler(OSError)
async def storage_error(request, exc):
    return JSONResponse(
        {"detail": "Local storage unavailable. Check the data directory."}, status_code=503
    )


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        {"detail": "Invalid input. Check required fields and supported values."},
        status_code=422,
    )


def rejected(request: Request):
    path = request.scope["path"]
    if path.startswith("/api/lab"):
        if any(
            len(request.headers.getlist(h)) > 1
            for h in (
                "origin",
                "authorization",
                "x-workspace",
                "content-length",
                "content-type",
            )
        ):
            return JSONResponse({"detail": "Ambiguous headers."}, status_code=400)
        origin = request.headers.get("origin")
        if origin and origin not in {
            "http://127.0.0.1:8000",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:4173",
        }:
            return JSONResponse({"detail": "Untrusted origin."}, status_code=403)
        valid = lab.authenticated(request.headers.get("authorization", ""))
        if not request.app.state.limits.allow(valid, path):
            return JSONResponse(
                {"detail": "Request limit reached. Retry in a minute."},
                status_code=429,
                headers={"Retry-After": "60"},
            )
        if not valid:
            return JSONResponse(
                {"detail": "Invalid or expired operator code."},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
        if request.method == "POST":
            size = request.headers.get("content-length", "")
            if (
                not size.isascii()
                or not size.isdigit()
                or len(size) > 6
                or int(size) > 98304
                or request.headers.get("transfer-encoding")
            ):
                return JSONResponse(
                    {"detail": "Body must be bounded and under 96 KiB."}, status_code=413
                )
            if (
                int(size) > 0
                and request.headers.get("content-type", "").split(";")[0].strip().lower()
                != "application/json"
            ):
                return JSONResponse({"detail": "Use application/json."}, status_code=415)


@app.middleware("http")
async def guard(request: Request, call_next):
    response = rejected(request) or await call_next(request)
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "connect-src 'self'; object-src 'none'; base-uri 'none'; "
        "form-action 'none'; frame-ancestors 'none'"
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if (DIST / "index.html").is_file():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/")
    def dashboard():
        return FileResponse(DIST / "index.html")

    @app.get("/shield.svg")
    def icon():
        return FileResponse(DIST / "shield.svg")
