# Port gateway: the only container on publish_net besides nothing else.
# Wazuh indexer and dashboard sit only on the internal lab_net (no internet), and Docker
# does not publish ports of internal-only containers, so this socat relay forwards the two
# host ports (bound to 127.0.0.1) into lab_net. TLS passes through untouched.
FROM alpine:3.20
RUN apk add --no-cache socat
EXPOSE 9200 5601
CMD ["sh", "-c", "socat TCP-LISTEN:9200,fork,reuseaddr TCP:wazuh.indexer:9200 & exec socat TCP-LISTEN:5601,fork,reuseaddr TCP:wazuh.dashboard:5601"]
