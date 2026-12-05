"""Attack -> detection tests: run an attack in the lab, expect a specific Wazuh alert."""

from pathlib import Path

from lab import now_utc, run_attack, wait_for_file
from wazuh_client import search_alerts

REPO = Path(__file__).resolve().parent.parent


def test_scenario_01_recon() -> None:
    since = now_utc()
    run_attack("01-recon.sh")
    alerts = search_alerts("100110", since)
    assert alerts
    assert "T1046" in alerts[0]["rule"]["mitre"]["id"]


def test_scenario_02_bruteforce_success() -> None:
    since = now_utc()
    run_attack("02-bruteforce.sh")
    assert search_alerts("100120", since)


def test_scenario_02_typo_no_alert() -> None:
    since = now_utc()
    run_attack("02-typo.sh", service="workstation")  # 2 wrong + 1 correct, legit user
    assert search_alerts("5715", since)
    assert search_alerts("100120", since, timeout_s=30) == []


def test_scenario_03_sqli() -> None:
    since = now_utc()
    run_attack("03-sqli.sh")
    assert search_alerts("100131", since)


def test_scenario_04_webshell() -> None:
    since = now_utc()
    run_attack("04-webshell.sh")
    assert search_alerts("100142", since)


def test_scenario_04_image_upload_no_alert() -> None:
    since = now_utc()
    run_attack("04-image-upload.sh")
    assert search_alerts("554", since)
    assert search_alerts("100140", since, timeout_s=30) == []


def test_enricher_writes_report_for_bruteforce() -> None:
    since = now_utc()
    run_attack("02-bruteforce.sh")
    assert search_alerts("100120", since)
    assert wait_for_file(REPO / "reports/auto", "*-100120.md", newer_than=since, timeout_s=120)
