"""Wazuh integration: enrich an alert's source IP with threat intel and write a report.

Fail-open by design: the alert pipeline must never be blocked, so main() always
returns 0 and a lookup failure still produces a report (marked "erişilemedi").

Privacy: private/internal IPs are NEVER sent to the external API. Only IPs that are
public — or a lab IP explicitly mapped to a public one in sim_ips.json for the demo —
are looked up. The sim mapping is a simulation, documented in the README.
"""

import ipaddress
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import intel

_HERE = Path(__file__).resolve().parent


def _load_sim_map() -> dict[str, str]:
    raw = os.environ.get("SIM_IPS")
    if raw:
        return json.loads(raw)
    f = _HERE / "sim_ips.json"
    return json.loads(f.read_text()) if f.exists() else {}


def enrich_ip(ip: str, sim_map: dict[str, str]) -> dict:
    """Look up an IP's threat intel, honouring the sim map and skipping internal IPs."""
    effective = sim_map.get(ip, ip)
    try:
        is_private = ipaddress.ip_address(effective).is_private
    except ValueError:
        is_private = True
    if is_private:
        return {"ip": ip, "effective_ip": effective, "status": "internal", "data": {}}
    try:
        data = intel.lookup_ip(effective)
    except intel.IntelError:
        return {"ip": ip, "effective_ip": effective, "status": "erişilemedi", "data": {}}
    return {"ip": ip, "effective_ip": effective, "status": "ok", "data": data}


def render_report(alert: dict, enrichment: dict) -> str:
    rule = alert.get("rule", {})
    mitre = rule.get("mitre", {}).get("id", [])
    agent = alert.get("agent", {}).get("name", "N/A")
    e = enrichment
    lines = [
        f"# Zenginleştirilmiş Alarm — Kural {rule.get('id', '?')}",
        "",
        "## Özet",
        f"- Ajan: {agent}",
        f"- Zaman (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        "",
        "## Kural",
        f"- ID: {rule.get('id', '?')}",
        f"- Seviye: {rule.get('level', '?')}",
        f"- Açıklama: {rule.get('description', 'N/A')}",
        "",
        "## MITRE ATT&CK",
        ("- " + ", ".join(mitre)) if mitre else "- (yok)",
        "",
        "## Kaynak IP zenginleştirmesi",
        f"- Alarm IP: {e.get('ip', 'N/A')}",
        f"- Sorgulanan IP: {e.get('effective_ip', 'N/A')}",
        f"- Durum: {e.get('status', 'N/A')}",
    ]
    data = e.get("data", {})
    if e.get("status") == "ok" and data:
        proxy = "Evet" if (data.get("proxy") or data.get("hosting")) else "Hayır"
        lines += [
            f"- Ülke: {data.get('country', 'N/A')} ({data.get('countryCode', 'N/A')})",
            f"- Şehir: {data.get('city', 'N/A')}",
            f"- ISP/Org: {data.get('isp', 'N/A')} / {data.get('org', 'N/A')}",
            f"- ASN: {data.get('as', 'N/A')}",
            f"- Proxy/VPN/Hosting: {proxy}",
        ]
    elif e.get("status") == "internal":
        lines.append("- (İç/özel IP; dış sorgu yapılmadı.)")
    else:
        lines.append("- (Tehdit istihbaratına erişilemedi; alarm akışı etkilenmedi.)")
    lines += [
        "",
        "## Önerilen aksiyon",
        "- Kaynağı doğrula; gerekirse IP'yi engelle (Task 9 active response).",
        "- İlgili olay raporunu (`reports/0N-*.md`) incele.",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    # Wazuh calls: custom-enricher <alert_file> [api_key] [hook_url]
    try:
        alert = json.loads(Path(argv[1]).read_text())
        srcip = alert.get("data", {}).get("srcip", "")
        enrichment = enrich_ip(srcip, _load_sim_map()) if srcip else {
            "ip": "", "effective_ip": "", "status": "internal", "data": {}}
        report = render_report(alert, enrichment)
        out_dir = Path(os.environ.get("REPORTS_DIR", _HERE))
        out_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        rid = alert.get("rule", {}).get("id", "unknown")
        (out_dir / f"{ts}-{rid}.md").write_text(report)
    except Exception as e:  # fail-open: never break the alert pipeline
        sys.stderr.write(f"enricher error (ignored): {e}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
