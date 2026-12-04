# Victim host: OpenSSH (weak lab account), nginx + Flask app (gunicorn) + php-fpm, Wazuh agent.
FROM ubuntu:24.04

ARG WAZUH_VERSION
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl gnupg openssh-server rsyslog \
    nginx php8.3-fpm python3-flask gunicorn \
    suricata suricata-update jq \
 && curl -fsSL https://packages.wazuh.com/key/GPG-KEY-WAZUH | gpg --dearmor -o /usr/share/keyrings/wazuh.gpg \
 && echo "deb [signed-by=/usr/share/keyrings/wazuh.gpg] https://packages.wazuh.com/4.x/apt/ stable main" > /etc/apt/sources.list.d/wazuh.list \
 && apt-get update \
 && apt-get install -y --no-install-recommends "wazuh-agent=${WAZUH_VERSION}-1" \
 && rm -rf /var/lib/apt/lists/* \
 && mkdir -p /run/sshd /run/php \
 && rm -f /etc/nginx/sites-enabled/default /etc/php/8.3/fpm/pool.d/www.conf \
 && suricata-update --no-test --no-reload 2>&1 | tail -2

COPY victim/conf/sshd_config /etc/ssh/sshd_config
COPY victim/conf/nginx.conf /etc/nginx/lab/vulnerable.conf
COPY victim/conf/nginx-hardened.conf /etc/nginx/lab/hardened.conf
COPY victim/conf/php-fpm-pool.conf /etc/php/8.3/fpm/pool.d/lab.conf
COPY victim/conf/suricata.yaml /etc/suricata/suricata.yaml
COPY app/ /srv/app/
COPY --chown=root:wazuh victim/conf/ossec.conf /var/ossec/etc/ossec.conf
COPY victim/entrypoint.sh /entrypoint.sh
COPY victim/agent-ready.sh /usr/local/bin/agent-ready
RUN chmod 640 /var/ossec/etc/ossec.conf && chmod +x /entrypoint.sh /usr/local/bin/agent-ready

ENTRYPOINT ["/entrypoint.sh"]
