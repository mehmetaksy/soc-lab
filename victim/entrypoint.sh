#!/usr/bin/env bash
# Start the victim's services, then the Wazuh agent (it enrolls with the manager itself).
set -euo pipefail

: "${LAB_SSH_USER:?LAB_SSH_USER must be set}"
: "${LAB_SSH_PASSWORD:?LAB_SSH_PASSWORD must be set}"

if ! id "$LAB_SSH_USER" >/dev/null 2>&1; then
  useradd -m -s /bin/bash "$LAB_SSH_USER"
fi
echo "${LAB_SSH_USER}:${LAB_SSH_PASSWORD}" | chpasswd

touch /var/log/auth.log
chown syslog:adm /var/log/auth.log
rsyslogd
/usr/sbin/sshd
/var/ossec/bin/wazuh-control start

# Keep the container alive and surface the agent log in `docker compose logs`.
exec tail -F /var/ossec/logs/ossec.log
