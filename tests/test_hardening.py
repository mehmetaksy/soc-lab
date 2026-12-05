"""Runs against a stack started with `make up-hardened`: the attacks must fail."""

import pytest

from lab import run_attack


@pytest.mark.hardened
def test_bruteforce_fails_when_hardened() -> None:
    r = run_attack("02-bruteforce.sh", check=False)
    assert "1 valid password found" not in r.stdout
    assert "valid password found" not in r.stdout
