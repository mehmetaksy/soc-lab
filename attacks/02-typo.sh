#!/usr/bin/env bash
# Legitimate user fat-fingering their password: 2 wrong tries then the correct one.
# Runs from the workstation (its own IP). Must produce a 5715 success alert but
# must NOT trigger the brute-force correlation 100120 (only 2 failures).
set -uo pipefail
ssh_try() {
  sshpass -p "$1" ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
    -o LogLevel=ERROR -o ConnectTimeout=5 "${LAB_SSH_USER}@victim" 'true' 2>/dev/null
}
ssh_try "wrong-pass-1" || true
ssh_try "wrong-pass-2" || true
ssh_try "$LAB_SSH_PASSWORD"   # correct
