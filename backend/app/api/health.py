from typing import Literal

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel

from app.storage import sqlite_ready

router = APIRouter(prefix="/api/health", tags=["health"])


class Liveness(BaseModel):
    status: Literal["ok"] = "ok"


class Readiness(BaseModel):
    status: Literal["ready", "unavailable"]
    sqlite: Literal["ok", "unavailable"]


@router.get("/live")
def live(response: Response) -> Liveness:
    response.headers["Cache-Control"] = "no-store"
    return Liveness()


@router.get("/ready", responses={503: {"model": Readiness}})
def ready(response: Response, available: bool = Depends(sqlite_ready)) -> Readiness:
    response.headers["Cache-Control"] = "no-store"
    if not available:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return Readiness(status="unavailable", sqlite="unavailable")
    return Readiness(status="ready", sqlite="ok")
