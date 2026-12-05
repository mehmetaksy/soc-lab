CERTS := wazuh/config/wazuh_indexer_ssl_certs/root-ca.pem

.PHONY: up up-hardened down certs test-pipeline test-detections test-hardening lint-sigma

## Start the lab and wait until the indexer and dashboard are ready.
up: .env $(CERTS)
	docker compose up -d --build
	./scripts/wait-healthy.sh

## Same lab with every fix enabled (safe SQL, upload allowlist, no PHP in uploads).
up-hardened: .env $(CERTS)
	HARDENED=1 docker compose up -d --build
	./scripts/wait-healthy.sh

## Stop the lab (data volumes are kept; use `docker compose down -v` to wipe them).
down:
	docker compose down

## Generate the lab's self-signed TLS certificates (once).
certs: $(CERTS)
$(CERTS):
	docker compose -f wazuh/generate-indexer-certs.yml run --rm generator

.env:
	@echo "Missing .env -- run: cp .env.example .env" >&2; exit 1

test-pipeline:
	.venv/bin/pytest tests/test_pipeline.py -v

## Run the attack->detection scenario tests (lab must be up).
test-detections:
	.venv/bin/pytest tests/test_detections.py -v

## Run the hardening tests (lab must be up via `make up-hardened`).
test-hardening:
	.venv/bin/pytest tests/test_hardening.py -v -m hardened

## Check the Sigma rules parse and validate.
## SSL_CERT_FILE points sigma's MITRE ATT&CK validator at certifi's CA bundle
## (macOS Python has no system bundle); the validator needs network access.
lint-sigma:
	SSL_CERT_FILE="$$(.venv/bin/python -c 'import certifi;print(certifi.where())')" .venv/bin/sigma check rules/sigma
