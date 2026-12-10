"""Render bepul xizmatida Aqldor web, API va botni birga ishga tushiradi."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_migrations() -> None:
    for script in ("scripts/migrate.py", "scripts/migrate_academy.py"):
        print(f"[Aqldor] {script} ishga tushirilmoqda...", flush=True)
        subprocess.run([sys.executable, script], cwd=ROOT, check=True)


def start_process(name: str, command: list[str], cwd: Path, env: dict[str, str]) -> subprocess.Popen:
    print(f"[Aqldor] {name} ishga tushirilmoqda...", flush=True)
    return subprocess.Popen(command, cwd=cwd, env=env)


def main() -> None:
    run_migrations()

    api_env = os.environ.copy()
    api_env["ACADEMY_COOKIE_SECURE"] = "true"
    api_env["APP_ENV"] = "production"

    web_env = os.environ.copy()
    web_env["HOSTNAME"] = "0.0.0.0"
    web_env["PORT"] = os.getenv("PORT", "3000")
    web_env["API_INTERNAL_URL"] = "http://127.0.0.1:8012"
    web_env["NEXT_TELEMETRY_DISABLED"] = "1"

    standalone = ROOT / "web" / ".next" / "standalone"
    processes: list[tuple[str, subprocess.Popen]] = []
    stop_requested = False

    def request_stop(_signum: int, _frame: object) -> None:
        nonlocal stop_requested
        stop_requested = True

    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, request_stop)

    try:
        processes.append(("bot", start_process(
            "bot",
            [sys.executable, "-m", "bot.main"],
            ROOT,
            os.environ.copy(),
        )))
        processes.append(("api", start_process(
            "api",
            [sys.executable, "-m", "uvicorn", "academy.api.main:app", "--host", "127.0.0.1", "--port", "8012", "--log-level", "info"],
            ROOT,
            api_env,
        )))
        processes.append(("web", start_process(
            "web",
            ["node", "server.js"],
            standalone,
            web_env,
        )))

        while not stop_requested:
            failed: list[tuple[str, subprocess.Popen]] = []
            for name, process in processes:
                code = process.poll()
                if code is not None:
                    failed.append((name, process))
                    print(f"[Aqldor] {name} to'xtadi (kod={code}).", flush=True)
            if failed:
                raise SystemExit(1)
            time.sleep(1)
    finally:
        print("[Aqldor] Xizmatlar to'xtatilmoqda...", flush=True)
        for _name, process in reversed(processes):
            if process.poll() is None:
                process.terminate()
        deadline = time.time() + 15
        for _name, process in processes:
            try:
                process.wait(timeout=max(1, int(deadline - time.time())))
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


if __name__ == "__main__":
    main()
