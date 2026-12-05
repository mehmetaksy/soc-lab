"""Enricher unit tests. Network calls are monkeypatched; nothing leaves the host."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import intel  # noqa: E402
from enricher import enrich_ip, main  # noqa: E402

SAMPLE_ALERT_100120 = {
    "rule": {
        "id": "100120",
        "level": 12,
        "description": "Successful SSH login after a brute-force attack",
        "mitre": {"id": ["T1110.001", "T1078"]},
    },
    "data": {"srcip": "172.20.0.5"},
    "agent": {"name": "victim"},
}


def test_private_ip_not_queried(monkeypatch: pytest.MonkeyPatch) -> None:
    called: list[str] = []
    monkeypatch.setattr(intel, "lookup_ip", lambda ip, timeout_s=5.0: called.append(ip))
    assert enrich_ip("172.20.0.5", {})["status"] == "internal"
    assert called == []


def test_simulated_ip_is_queried(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intel, "lookup_ip", lambda ip, timeout_s=5.0: {"country": "NL"})
    r = enrich_ip("172.20.0.5", {"172.20.0.5": "185.220.101.1"})
    assert r["status"] == "ok" and r["effective_ip"] == "185.220.101.1"


def test_report_written_when_lookup_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def boom(ip: str, timeout_s: float = 5.0) -> dict:
        raise intel.IntelError("timeout")

    monkeypatch.setattr(intel, "lookup_ip", boom)
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path))
    # map the private srcip to a public IP so a lookup is attempted (and fails)
    monkeypatch.setenv("SIM_IPS", json.dumps({"172.20.0.5": "185.220.101.1"}))
    alert_file = tmp_path / "alert.json"
    alert_file.write_text(json.dumps(SAMPLE_ALERT_100120))
    assert main(["custom-enricher", str(alert_file)]) == 0
    report = next(tmp_path.glob("*-100120.md")).read_text()
    assert "erişilemedi" in report and "T1110.001" in report
