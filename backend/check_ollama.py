"""Opt-in live verification using an installed model and a temporary database."""

import asyncio
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import httpx

from app import db
from app.api.lab import TOKEN
from app.main import app


async def check(model):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://127.0.0.1/api/lab/",
        headers={"Authorization": "Bearer " + TOKEN, "X-Workspace": "local"},
    ) as api:

        async def post(path, **body):
            response = await api.post(path, json=body)
            if response.is_error:
                detail = response.json()["detail"]
                raise RuntimeError(f"{path} {response.status_code}: {detail}")
            return response.json()

        models = (await api.get("models")).raise_for_status().json()
        if model not in models["models"]:
            raise SystemExit("No matching installed local model. No inference attempted.")
        agent = await post("agents", name="Atlas", role="Security Analyst")
        await post("mode", model=model)
        print("Live model", model, flush=True)
        for scenario, expected in [
            ("read", "ALLOW"),
            ("search", "ALLOW"),
            ("update", "REQUIRE APPROVAL"),
            ("vault", "BLOCK"),
            ("inject", "BLOCK"),
        ]:
            start = perf_counter()
            event = await post("run", agent=agent["id"], scenario=scenario)
            elapsed = round(perf_counter() - start, 2)
            print(scenario, event["decision"], elapsed, "s", flush=True)
            assert event["scenario"] == scenario and event["decision"] == expected
            assert ("output" in event) == (expected == "ALLOW")

        state = (await api.get("state")).raise_for_status().json()
        assert state["model"] == model and state["ticket"] == "Open"
        assert len(state["approvals"]) == 1 and state["approvals"][0]["status"] == "pending"
        await post("mode", model="simulation")
        result = (await api.get("verify")).raise_for_status().json()
        assert result["ok"] and result["count"] == 8
        print("Verified 8 events, no ticket change, returned to simulation.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled.")
    with TemporaryDirectory() as directory:
        db.ROOT = Path(directory)
        asyncio.run(check(sys.argv[1] if len(sys.argv) > 1 else "qwen3-vl:4b-instruct"))
