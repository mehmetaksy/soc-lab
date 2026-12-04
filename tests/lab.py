"""Helpers to drive the lab from tests: run attack scripts inside containers."""

import subprocess
from datetime import datetime, timezone
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent


def now_utc() -> datetime:
    """Current time in UTC; tests use it as the `since` bound for alert searches."""
    return datetime.now(timezone.utc)


def run_attack(
    script: str, *args: str, check: bool = True, service: str = "attacker"
) -> subprocess.CompletedProcess:
    """Run attacks/<script> inside a lab container via `docker compose exec`."""
    return subprocess.run(
        ["docker", "compose", "exec", "-T", service, "bash", f"/attacks/{script}", *args],
        cwd=LAB_DIR, capture_output=True, text=True, check=check, timeout=300,
    )
