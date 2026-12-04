#!/usr/bin/env bash
# Wait until the Wazuh indexer reports green/yellow health, the dashboard answers,
# and the victim's agent is collecting logs (see victim/agent-ready.sh).
# Usage: scripts/wait-healthy.sh [timeout_seconds]   (default 300)
set -euo pipefail

cd "$(dirname "$0")/.."
timeout_s="${1:-300}"

env_value() {  # read one KEY from .env without sourcing it
  grep -E "^$1=" .env | head -n1 | cut -d= -f2-
}
user="$(env_value INDEXER_USERNAME)"
pass="$(env_value INDEXER_PASSWORD)"

deadline=$(( $(date +%s) + timeout_s ))
indexer_ok=0
dashboard_ok=0
while (( $(date +%s) < deadline )); do
  if (( ! indexer_ok )); then
    health="$(curl -sk -u "$user:$pass" https://127.0.0.1:9200/_cluster/health || true)"
    if grep -qE '"status":"(green|yellow)"' <<<"$health"; then
      indexer_ok=1
      echo "indexer: healthy"
    fi
  fi
  if (( indexer_ok )); then
    code="$(curl -sk -o /dev/null -w '%{http_code}' https://127.0.0.1:443 || true)"
    if [[ "$code" == "200" || "$code" == "302" ]]; then
      dashboard_ok=1
    fi
  fi
  if (( indexer_ok && dashboard_ok )); then
    if docker compose ps --services --status running | grep -qx victim; then
      if docker compose exec -T victim agent-ready; then
        echo "dashboard: up; victim agent: collecting logs"
        exit 0
      fi
    else
      echo "dashboard: up (no victim service running)"
      exit 0
    fi
  fi
  sleep 5
done

echo "timeout after ${timeout_s}s (indexer_ok=$indexer_ok dashboard_ok=$dashboard_ok)" >&2
exit 1
