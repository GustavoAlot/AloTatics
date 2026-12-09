"""Build and supervise an isolated production portfolio preview. Ctrl+C stops both servers."""

import argparse
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[1]


def ensure_free(port: int) -> None:
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", port))
        except OSError:
            raise RuntimeError(
                f"Port {port} is occupied; no process was stopped"
            ) from None


def stop(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    try:
        if os.name == "nt":
            process.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=8)
    except (OSError, subprocess.TimeoutExpired):
        if process.poll() is None:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            else:
                os.killpg(process.pid, signal.SIGKILL)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    raise RuntimeError(
                        f"Unable to stop preview child PID {process.pid}"
                    ) from None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--directory", type=Path, default=ROOT / ".artifacts/portfolio/current"
    )
    parser.add_argument("--api-port", type=int, default=8001)
    parser.add_argument("--web-port", type=int, default=3001)
    parser.add_argument(
        "--check", action="store_true", help="Run HTTP checks, then stop both servers"
    )
    args = parser.parse_args()
    directory = args.directory.resolve(strict=True)
    if not all(1 <= port <= 65535 for port in (args.api_port, args.web_port)):
        parser.error("Ports must be between 1 and 65535")
    if args.api_port == args.web_port:
        parser.error("Choose different API and web ports")
    ensure_free(args.api_port)
    ensure_free(args.web_port)
    python = ROOT / (
        ".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python"
    )
    node = shutil.which("node")
    if not node or not python.is_file():
        raise RuntimeError(
            "Install the repository's local Python and Node dependencies first"
        )
    environment = os.environ.copy()
    for name in ("RIOT_API_KEY", "GEMINI_API_KEY", "DATABASE_URL"):
        environment.pop(name, None)
    environment["NEXT_PUBLIC_API_URL"] = f"http://127.0.0.1:{args.api_port}"
    environment["NEXT_PUBLIC_PORTFOLIO_MODE"] = "true"
    environment["ALOTACTICS_PORTFOLIO_PREVIEW"] = "1"
    environment["NEXT_TELEMETRY_DISABLED"] = "1"
    next_cli = str(ROOT / "node_modules/next/dist/bin/next")
    print(
        "Building the portfolio preview; the local development setup is preserved.",
        flush=True,
    )
    children: list[subprocess.Popen[bytes]] = []
    options = (
        {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
        if os.name == "nt"
        else {"start_new_session": True}
    )
    try:
        build = subprocess.Popen(
            [node, str(ROOT / "scripts/build_portfolio_web.mjs")],
            cwd=ROOT / "apps/web",
            env=environment,
            **options,
        )
        children.append(build)
        if build.wait() != 0:
            raise RuntimeError("Portfolio frontend build failed; no server was started")
        children.clear()
        children.append(
            subprocess.Popen(
                [
                    str(python),
                    str(ROOT / "scripts/serve_portfolio.py"),
                    "--directory",
                    str(directory),
                    "--port",
                    str(args.api_port),
                    "--origin",
                    f"http://127.0.0.1:{args.web_port}",
                    "--origin",
                    f"http://localhost:{args.web_port}",
                ],
                cwd=ROOT,
                env=environment,
                **options,
            )
        )
        opener = build_opener(ProxyHandler({}))
        deadline = time.monotonic() + 15
        while True:
            if children[0].poll() is not None:
                raise RuntimeError("Portfolio API could not start; review the artifact")
            try:
                with opener.open(
                    f"http://127.0.0.1:{args.api_port}/health/ready", timeout=1
                ):
                    break
            except (URLError, TimeoutError):
                if time.monotonic() >= deadline:
                    raise RuntimeError("Portfolio API readiness timed out") from None
                time.sleep(0.2)
        children.append(
            subprocess.Popen(
                [
                    node,
                    next_cli,
                    "start",
                    "--hostname",
                    "127.0.0.1",
                    "--port",
                    str(args.web_port),
                ],
                cwd=ROOT / "apps/web",
                env=environment,
                **options,
            )
        )
        if args.check:
            deadline = time.monotonic() + 15
            while True:
                try:
                    with opener.open(
                        f"http://127.0.0.1:{args.web_port}/overview", timeout=2
                    ):
                        break
                except (URLError, TimeoutError):
                    if time.monotonic() >= deadline:
                        raise RuntimeError(
                            "Portfolio web readiness timed out"
                        ) from None
                    time.sleep(0.2)
            for path in ("/history", "/coach", "/insights", "/privacy"):
                with opener.open(f"http://127.0.0.1:{args.web_port}{path}", timeout=5):
                    pass
            print(
                "Production preview HTTP checks passed; stopping both servers.",
                flush=True,
            )
            return 0
        quit_requested = threading.Event()

        def read_console() -> None:
            while True:
                line = sys.stdin.readline()
                if not line:
                    return
                if line.strip().lower() == "q":
                    quit_requested.set()
                    return

        threading.Thread(target=read_console, daemon=True).start()
        print(
            f"Portfolio: http://localhost:{args.web_port} — Ctrl+C or q + Enter stops this preview.",
            flush=True,
        )
        while all(child.poll() is None for child in children):
            if quit_requested.wait(timeout=0.5):
                return 0
        return 1
    except KeyboardInterrupt:
        print("Stopping the portfolio preview.", flush=True)
        return 0
    finally:
        for child in reversed(children):
            stop(child)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1) from None
