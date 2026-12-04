# Victim host: OpenSSH (deliberately weak lab account) + Wazuh agent.
# Later tasks add nginx, the Flask app, php-fpm and Suricata.
FROM ubuntu:24.04

ARG WAZUH_VERSION
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl gnupg openssh-server rsyslog \
 && curl -fsSL https://packages.wazuh.com/key/GPG-KEY-WAZUH | gpg --dearmor -o /usr/share/keyrings/wazuh.gpg \
 && echo "deb [signed-by=/usr/share/keyrings/wazuh.gpg] https://packages.wazuh.com/4.x/apt/ stable main" > /etc/apt/sources.list.d/wazuh.list \
 && apt-get update \
 && apt-get install -y --no-install-recommends "wazuh-agent=${WAZUH_VERSION}-1" \
 && rm -rf /var/lib/apt/lists/* \
 && mkdir -p /run/sshd

COPY conf/sshd_config /etc/ssh/sshd_config
COPY --chown=root:wazuh conf/ossec.conf /var/ossec/etc/ossec.conf
COPY entrypoint.sh /entrypoint.sh
COPY agent-ready.sh /usr/local/bin/agent-ready
RUN chmod 640 /var/ossec/etc/ossec.conf && chmod +x /entrypoint.sh /usr/local/bin/agent-ready

ENTRYPOINT ["/entrypoint.sh"]
