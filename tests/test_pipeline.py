"""End-to-end checks that the Wazuh pipeline is up and processing events."""

import subprocess

import pytest
import requests


def test_indexer_is_up(indexer_auth: tuple[str, str]) -> None:
    r = requests.get("https://127.0.0.1:9200/_cluster/health", auth=indexer_auth, verify=False, timeout=10)
    assert r.status_code == 200
    assert r.json()["status"] in ("green", "yellow")


def test_dashboard_is_up() -> None:
    r = requests.get("https://127.0.0.1:443", verify=False, timeout=10, allow_redirects=False)
    assert r.status_code in (200, 302)


def _can_reach_internet(service: str) -> bool:
    """Try a TCP connect to 1.1.1.1:443 from inside a lab container."""
    probe = 'timeout 5 bash -c "exec 3<>/dev/tcp/1.1.1.1/443" 2>/dev/null && echo REACHABLE || echo BLOCKED'
    result = subprocess.run(
        ["docker", "compose", "exec", "-T", service, "bash", "-c", probe],
        capture_output=True, text=True, timeout=30, check=True,
    )
    return result.stdout.strip().endswith("REACHABLE")


@pytest.mark.parametrize("service", ["wazuh.indexer", "wazuh.dashboard"])
def test_lab_services_have_no_internet(service: str) -> None:
    assert not _can_reach_internet(service)


def test_manager_has_internet_for_enrichment() -> None:
    assert _can_reach_internet("wazuh.manager")
