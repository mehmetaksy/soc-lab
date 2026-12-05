#!/usr/bin/env bash
# Start the victim's services, then the Wazuh agent (it enrolls with the manager itself).
set -euo pipefail

: "${LAB_SSH_USER:?LAB_SSH_USER must be set}"
: "${LAB_SSH_PASSWORD:?LAB_SSH_PASSWORD must be set}"
: "${APP_ADMIN_PASSWORD:?APP_ADMIN_PASSWORD must be set}"

if ! id "$LAB_SSH_USER" >/dev/null 2>&1; then
  useradd -m -s /bin/bash "$LAB_SSH_USER"
fi
echo "${LAB_SSH_USER}:${LAB_SSH_PASSWORD}" | chpasswd

# Web stack. HARDENED=1 selects the safe nginx config and the app's safe code paths.
if [[ "${HARDENED:-0}" == "1" ]]; then
  ln -sf /etc/nginx/lab/hardened.conf /etc/nginx/sites-enabled/lab.conf
  # Hardened SSH: keys only, no password guessing possible.
  sed -i "s/^PasswordAuthentication .*/PasswordAuthentication no/" /etc/ssh/sshd_config
else
  ln -sf /etc/nginx/lab/vulnerable.conf /etc/nginx/sites-enabled/lab.conf
fi
mkdir -p /srv/app/uploads /srv/app/data
chown -R www-data:www-data /srv/app/uploads /srv/app/data
php-fpm8.3 --daemonize
nginx
gunicorn --daemon --bind 127.0.0.1:8000 --workers 2 --user www-data --group www-data \
  --chdir /srv/app --env HARDENED="${HARDENED:-0}" --env APP_ADMIN_PASSWORD="$APP_ADMIN_PASSWORD" \
  --access-logfile /var/log/gunicorn-access.log --error-logfile /var/log/gunicorn-error.log \
  'app:create_app()'

mkdir -p /var/log/suricata
touch /var/log/suricata/eve.json
# Suricata sniffs eth0; needs NET_ADMIN/NET_RAW (granted in docker-compose.yml).
suricata -D -c /etc/suricata/suricata.yaml -i eth0 >/var/log/suricata/stdout.log 2>&1 || \
  echo "WARN: suricata failed to start (see /var/log/suricata/stdout.log)"

# Log every auth attempt distinctly (rsyslog collapses repeats into
# "message repeated N times", which hides brute-force volume from Wazuh).
echo '\$RepeatedMsgReduction off' > /etc/rsyslog.d/00-lab-no-dedup.conf
touch /var/log/auth.log
chown syslog:adm /var/log/auth.log
rsyslogd
/usr/sbin/sshd
/var/ossec/bin/wazuh-control start

# Keep the container alive and surface the agent log in `docker compose logs`.
exec tail -F /var/ossec/logs/ossec.log
