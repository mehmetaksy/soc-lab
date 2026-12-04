# Attacker host: Kali with the tools the scenarios use. Lives only on the internal lab_net.
FROM kalilinux/kali-rolling
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends nmap hydra sqlmap curl sshpass openssh-client ca-certificates \
 && rm -rf /var/lib/apt/lists/*
CMD ["sleep", "infinity"]
