"""Start one local API with the project virtualenv, from any working directory."""

import os
import socket
from errno import EADDRINUSE
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def port_in_use(port: int = 8000) -> bool:
    # Binding checks local ownership without depending on firewall/connect timeouts.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            probe.bind(("127.0.0.1", port))
        return False
    except OSError as error:
        if error.errno == EADDRINUSE:
            return True
        raise RuntimeError(
            "Could not reserve the local API port. Check local processes and permissions."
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
