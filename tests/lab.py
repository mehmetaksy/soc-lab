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


def wait_for_file(
    directory: Path, pattern: str, newer_than: datetime, timeout_s: int = 60
) -> Path | None:
    """Return the first file matching `pattern` in `directory` with an mtime at or
    after `newer_than`, polling until `timeout_s`; None if none appears in time."""
    import time

    deadline = time.monotonic() + timeout_s
    cutoff = newer_than.timestamp()
    while time.monotonic() < deadline:
        for f in sorted(directory.glob(pattern)):
            if f.stat().st_mtime >= cutoff - 1:
                return f
        time.sleep(2)
    return None
