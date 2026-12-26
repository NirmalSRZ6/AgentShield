"""Exercise the real TypeScript API client over an ephemeral loopback listener."""

import os
import socket
import subprocess
import threading
import time
from pathlib import Path

import uvicorn

from app.api.lab import TOKEN
from app.main import app


def test_browser_client():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app, log_level="error", access_log=False))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.03)
            subprocess.run(
                ["node", "tests/contract.mjs"],
                check=True,
                timeout=30,
                cwd=Path(__file__).resolve().parents[2] / "frontend",
                env={
                    **os.environ,
                    "CODE": TOKEN,
                    "ORIGIN": f"http://127.0.0.1:{sock.getsockname()[1]}",
                },
            )
        finally:
            server.should_exit = True
            thread.join(5)
