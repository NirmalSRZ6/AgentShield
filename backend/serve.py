"""Single-process local console. Access code lives only for this process."""

import sys

import uvicorn

from app.api.lab import TOKEN
from app.main import DIST, app


def main(container=False):
    if not sys.stdout.isatty():
        raise SystemExit("Run interactively. Do not redirect the operator code to a log.")
    if not (DIST / "index.html").is_file():
        raise SystemExit("Build the frontend first.")
    print("\nAgentShield  |  http://127.0.0.1:8000")
    print("The code expires after 8 hours. Restart to issue a new one.")
    print("Private operator code for this launch (do not share):", TOKEN, flush=True)
    uvicorn.run(
        app,
        host="0.0.0.0" if container else "127.0.0.1",
        port=8000,
        proxy_headers=False,
        limit_concurrency=32,
        timeout_keep_alive=5,
        ws="none",
        access_log=False,
        server_header=False,
    )


if __name__ == "__main__":
    main(sys.argv[1:] == ["--container"])
