"""Shared pytest fixtures for the SOC lab integration tests."""

from pathlib import Path

import pytest

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def read_env(path: Path = ENV_FILE) -> dict[str, str]:
    """Parse KEY=VALUE lines from the lab's .env file (comments and blanks skipped)."""
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


@pytest.fixture(scope="session")
def indexer_auth() -> tuple[str, str]:
    """Indexer credentials from .env, used for HTTP basic auth."""
    env = read_env()
    return env["INDEXER_USERNAME"], env["INDEXER_PASSWORD"]
