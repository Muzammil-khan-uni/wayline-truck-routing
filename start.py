"""Run the included release on this computer with Python 3.11 or 3.12."""

import argparse
import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument(
        "--env-file", type=Path, help="Read a trusted local settings file in place"
    )
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Choose a port from 1 to 65535.")
    if args.env_file and not args.env_file.is_file():
        parser.error("The settings file was not found. Check the --env-file path.")
    if not (ROOT / "frontend/dist/index.html").is_file():
        raise SystemExit(
            "Run npm ci and npm run build in frontend first, or use the release ZIP."
        )

    env_dir = ROOT / ".venv"
    python = env_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file():
        if sys.version_info[:2] not in {(3, 11), (3, 12)}:
            raise SystemExit(
                "Use Python 3.11 or 3.12. On Windows run py -3.11 start.py"
            )
        print("Creating a local Python environment...", flush=True)
        venv.create(env_dir, with_pip=True)
    # Exact pins already installed are satisfied locally, including offline.
    subprocess.run(
        [
            str(python),
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--no-cache-dir",
            "--quiet",
            "-r",
            "backend/requirements.txt",
        ],
        cwd=ROOT,
        check=True,
    )
    env = {**os.environ, "WAYLINE_BIND": "127.0.0.1", "PORT": str(args.port)}
    if args.env_file:
        env["WAYLINE_ENV_FILE"] = str(args.env_file.resolve())
    server = [str(python), str(ROOT / "backend/serve.py")]
    if not args.no_browser:
        server.append("--open")
    if os.name == "nt":
        # Keep Windows PowerShell attached to the server until Ctrl+C.
        try:
            raise SystemExit(subprocess.call(server, cwd=ROOT, env=env))
        except KeyboardInterrupt:
            return
    os.execve(str(python), server, env)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        raise SystemExit(
            "Setup failed. Check the pip error above and available disk space."
        ) from error
