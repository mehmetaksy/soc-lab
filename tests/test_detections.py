"""Attack -> detection tests: run an attack in the lab, expect a specific Wazuh alert."""

from lab import now_utc, run_attack
from wazuh_client import search_alerts


def test_scenario_01_recon() -> None:
    since = now_utc()
    run_attack("01-recon.sh")
    alerts = search_alerts("100110", since)
    assert alerts
    assert "T1046" in alerts[0]["rule"]["mitre"]["id"]
