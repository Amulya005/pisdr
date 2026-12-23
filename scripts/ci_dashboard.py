"""Run Chromium against a temporary synthetic model and production frontend."""
import os
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
import uvicorn

from recovery_model import fixture


def main():
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    frontend = root / "frontend"
    with TemporaryDirectory(prefix="pisdr-browser-") as folder, socket.socket() as sock:
        os.environ["PISDR_ARTIFACT_DIR"] = folder
        fixture(folder)
        from pisdr.product import app
        from pisdr.api import health

        if health().get("model_name") != "synthetic-smoke-test":
            raise RuntimeError("Expected a synthetic browser fixture")
        site = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
        site.mount("/api", app)
        site.mount("/", StaticFiles(directory=frontend / "dist-local", html=True))
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(site, access_log=False))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = monotonic() + 30
            while not server.started:
                if not thread.is_alive() or monotonic() >= deadline:
                    raise RuntimeError("Test server did not start")
                sleep(.05)
            result = subprocess.run(
                ["node", "node_modules/@playwright/test/cli.js", "test", "--reporter=list"],
                cwd=frontend, env={**os.environ, "PISDR_SYNTHETIC_URL": url,
                                  "PISDR_BROWSER": os.getenv("PISDR_BROWSER","chromium")})
            return result.returncode
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            if thread.is_alive():
                raise RuntimeError("Test server failed to stop")


if __name__ == "__main__":
    raise SystemExit(main())
