"""End-to-end checks that the Wazuh pipeline is up and processing events."""

import subprocess

import pytest
import requests

from lab import now_utc, run_attack
from wazuh_client import search_alerts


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


def test_ssh_login_is_ingested() -> None:
    since = now_utc()
    # From the workstation (a clean host): the attacker accumulates auth
    # failures during the brute-force scenario, so a login from it would fire
    # the higher "login after brute force" rule instead of a plain 5715.
    run_attack("00-ssh-login.sh", service="workstation")
    alerts = search_alerts("5715", since)
    assert alerts and alerts[0]["agent"]["name"] == "victim"
