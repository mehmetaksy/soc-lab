#!/usr/bin/env bash
# Exit 0 once the Wazuh agent is really collecting logs.
#
# On first enrollment the agent receives the manager's shared config (merged.mg),
# reloads itself, and logcollector re-opens auth.log at its END. Lines written
# before that reload are never sent. So: ready = merged.mg exists AND logcollector
# (re)started reading auth.log after merged.mg was written.
set -euo pipefail

merged=/var/ossec/etc/shared/merged.mg
[[ -f "$merged" ]] || exit 1

last="$(grep "Analyzing file: '/var/log/auth.log'" /var/ossec/logs/ossec.log | tail -n1 | cut -c1-19)"
[[ -n "$last" ]] || exit 1

last_epoch="$(date -d "${last//\//-}" +%s)"
merged_epoch="$(stat -c %Y "$merged")"
(( last_epoch >= merged_epoch ))
