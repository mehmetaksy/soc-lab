"""Shared pytest fixtures for the SOC lab integration tests."""

import pytest

from labenv import read_env


@pytest.fixture(scope="session")
def indexer_auth() -> tuple[str, str]:
    """Indexer credentials from .env, used for HTTP basic auth."""
    env = read_env()
    return env["INDEXER_USERNAME"], env["INDEXER_PASSWORD"]
