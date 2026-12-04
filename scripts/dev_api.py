"""Start one local API with the project virtualenv, from any working directory."""

import os
import socket
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def port_in_use() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", 8000), timeout=1):
            return True
    except ConnectionRefusedError:
        return False
    except OSError:
        raise RuntimeError(
            "Could not check the local API port; use an unrestricted terminal"
        ) from None


def main() -> int:
    if not PYTHON.is_file():
        print("Create .venv and install the API dependencies first. See README.md.")
        return 1
    try:
        if port_in_use():
            print(
                "Port 8000 is already in use. Reuse the API or stop its original terminal with Ctrl+C."
            )
            return 1
    except RuntimeError as error:
        print(str(error))
        return 1
    os.chdir(ROOT)
    os.execv(
        str(PYTHON),
        [
            str(PYTHON),
            "-m",
            "uvicorn",
            "app.main:create_app",
            "--factory",
            "--app-dir",
            str(ROOT / "apps/api"),
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
            "--reload",
            "--reload-dir",
            str(ROOT / "apps/api/app"),
            "--no-access-log",
            "--no-proxy-headers",
        ],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
