"""Small in-process benchmark using a private temporary SQLite directory."""

import asyncio
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from httpx import ASGITransport, AsyncClient

from app import db
from app.api.lab import TOKEN
from app.audit import record
from app.main import app


async def main():
    with TemporaryDirectory() as directory:
        db.ROOT = Path(directory)
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://127.0.0.1/api/lab/",
            headers={"X-Workspace": "demo", "Authorization": "Bearer " + TOKEN},
        ) as c:
            (await c.post("demo", json={})).raise_for_status()
            with db.transaction("demo") as (s, events):
                for _ in range(475):
                    record(events, s["agents"][0], "session")
            first = await c.get("state")
            first.raise_for_status()
            print(len(first.json()["events"]), "events")
            for path, headers in [
                ("state", {}),
                ("state", {"If-None-Match": first.headers.get("etag", "none")}),
                ("verify", {}),
            ]:
                times = []
                for _ in range(15):
                    start = perf_counter()
                    r = await c.get(path, headers=headers)
                    times.append(1000 * (perf_counter() - start))
                    assert r.status_code in (200, 304)
                print(
                    path,
                    r.status_code,
                    round(median(times), 2),
                    "ms median",
                    len(r.content),
                    "body bytes",
                )


if __name__ == "__main__":
    asyncio.run(main())
