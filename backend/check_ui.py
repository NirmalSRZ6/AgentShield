"""Exercise React against an ephemeral local API and a private, temporary data directory."""

import os
import socket
import subprocess
import threading
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn

from app import db
from app.api.lab import TOKEN
from app.main import app


def main():
    with TemporaryDirectory() as tmp, socket.socket() as sock:
        db.ROOT = Path(tmp)
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app, log_level="error", access_log=False))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(150):
                if server.started:
                    break
                time.sleep(0.03)
            if not server.started:
                raise RuntimeError("Test API failed to start.")
            env = {
                **os.environ,
                "CODE": TOKEN,
                "ORIGIN": f"http://127.0.0.1:{sock.getsockname()[1]}",
                "DEBUG_PRINT_LIMIT": "400",
            }
            result = subprocess.run(
                ["node", "node_modules/vitest/vitest.mjs", "run", "--coverage"],
                cwd=Path(__file__).resolve().parents[1] / "frontend",
                env=env,
                timeout=160,
            )
            return result.returncode
        finally:
            server.should_exit = True
            thread.join(10)


if __name__ == "__main__":
    raise SystemExit(main())
