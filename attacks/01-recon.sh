#!/usr/bin/env bash
# Scenario 1: network reconnaissance — a SYN + service scan of the victim.
# All traffic stays on the internal lab network. Expected: Wazuh rule 100110
# (many Suricata alerts from one source in a short window), MITRE T1046.
set -euo pipefail
nmap -sS -sV -T4 victim
