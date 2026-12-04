#!/usr/bin/env bash
# Scenario 0 (baseline): one successful SSH login to the victim with the correct password.
# Expected alert: Wazuh rule 5715 (sshd: authentication success).
set -euo pipefail
sshpass -p "$LAB_SSH_PASSWORD" ssh \
  -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR \
  "${LAB_SSH_USER}@victim" 'echo "login ok as $(whoami)"'
