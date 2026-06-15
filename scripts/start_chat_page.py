from __future__ import annotations

import os
from pathlib import Path
import socket
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
PYTHON = Path(r"C:\Users\Amadeus\miniconda3\envs\voice-vits\python.exe")
NPM = Path(r"C:\Program Files\nodejs\npm.cmd")


def port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.3)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def spawn(command: list[str], cwd: Path, stdout: Path, stderr: Path, env: dict[str, str] | None = None) -> None:
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    stdout_file = stdout.open("ab")
    stderr_file = stderr.open("ab")
    subprocess.Popen(
        command,
        cwd=cwd,
        stdout=stdout_file,
        stderr=stderr_file,
        env=env,
        creationflags=flags,
    )


def main() -> None:
    env = os.environ.copy()
    env["PATH"] = rf"C:\Program Files\nodejs;C:\Windows\System32;C:\Windows;{env.get('PATH', '')}"
    env["NEXT_PUBLIC_API_BASE_URL"] = "http://127.0.0.1:8011"

    if not port_open(8011):
        spawn(
            [str(PYTHON), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8011"],
            BACKEND,
            BACKEND / "server-8011.log",
            BACKEND / "server-8011.err.log",
        )

    if not port_open(3011):
        spawn(
            [str(NPM), "run", "dev", "--", "--hostname", "127.0.0.1", "--port", "3011"],
            FRONTEND,
            FRONTEND / "server-3011.log",
            FRONTEND / "server-3011.err.log",
            env=env,
        )

    print("Backend: http://127.0.0.1:8011")
    print("Frontend: http://127.0.0.1:3011")


if __name__ == "__main__":
    main()
