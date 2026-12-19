import json
import subprocess
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
REPO = "Ananyar2006/Team-Data-Hub"
API = f"https://api.github.com/repos/{REPO}"
PYTHON = str(ROOT / ".venv/bin/python")
SERVICE = "team-data-hub"
HEALTH = "http://127.0.0.1:8501/_stcore/health"


def run(*args):
    return subprocess.check_output(
        args, cwd=ROOT, text=True
    ).strip()


def github(path):
    request = Request(
        API + path,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "Team-Data-Hub-Deployer",
        },
    )
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def healthy():
    for _ in range(15):
        try:
            with urlopen(HEALTH, timeout=5) as response:
                if response.read().decode().strip() == "ok":
                    return True
        except Exception:
            pass
        time.sleep(2)
    return False


def deploy():
    current = run("git", "rev-parse", "HEAD")

    run("git", "fetch", "origin", "main")
    target = run("git", "rev-parse", "origin/main")

    if current == target:
        print("Application is already up to date.")
        return

    runs = github(
        "/actions/workflows/ci.yml/runs"
        f"?branch=main&event=push&head_sha={target}"
        "&per_page=1"
    )["workflow_runs"]

    if not runs or runs[0]["conclusion"] != "success":
        print("Deployment skipped: CI has not passed.")
        return

    if runs[0]["head_sha"] != target:
        raise RuntimeError("CI commit does not match target.")

    if run("git", "status", "--porcelain", "--untracked-files=no"):
        raise RuntimeError("Tracked files have local changes.")

    changed = run(
        "git", "diff", "--name-only", current, target
    ).splitlines()

    if any(
        p == "requirements.txt" or p.startswith("database/migrations/")
        or p == "database/schema.sql"
        for p in changed
    ):
        raise RuntimeError(
            "Dependency or schema changes require manual review."
        )

    try:
        run("git", "merge", "--ff-only", target)
        run(PYTHON, "-m", "compileall", "-q", "app.py")
        run("sudo", "-n", "systemctl", "restart", SERVICE)

        if not healthy():
            raise RuntimeError("Application health check failed.")

        print(f"Deployment successful: {target}")

    except Exception:
        run("git", "reset", "--hard", current)
        run("sudo", "-n", "systemctl", "restart", SERVICE)

        if not healthy():
            raise RuntimeError("Rollback health check failed.")

        print(f"Rolled back to {current}")
        raise


if __name__ == "__main__":
    deploy()
