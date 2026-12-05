"""Runs against a stack started with `make up-hardened`: the attacks must fail."""

import pytest

from lab import run_attack


@pytest.mark.hardened
def test_bruteforce_fails_when_hardened() -> None:
    r = run_attack("02-bruteforce.sh", check=False)
    assert "1 valid password found" not in r.stdout
    assert "valid password found" not in r.stdout


@pytest.mark.hardened
def test_sqli_bypass_fails_when_hardened() -> None:
    r = run_attack("03-sqli.sh", "--verify-bypass", check=False)
    assert "BYPASS_OK" not in r.stdout


@pytest.mark.hardened
def test_webshell_fails_when_hardened() -> None:
    r = run_attack("04-webshell.sh", check=False)
    assert "uid=" not in r.stdout
