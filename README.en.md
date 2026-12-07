# SOC Lab — Purple-Team Detection Lab with Wazuh

[🇹🇷 Türkçe](README.md) · **🇬🇧 English**

A single-node [Wazuh](https://wazuh.com) SIEM stack running on an isolated Docker
network, with a deliberately vulnerable victim host. Every attack scenario is
actually executed, detected in Wazuh by a custom correlation rule, and proven by a
test (attack → detection). The same lab can run in hardened mode with `HARDENED=1`;
in that mode the attacks fail.

> ⚠️ **Ethics and scope warning.** This lab is for educational purposes only and is
> designed to run on an **isolated lab network** (`lab_net`, `internal: true`). The
> vulnerable application and weak credentials it contains are insecure on purpose. Do
> **not** expose these components to the internet or any production network. The
> passwords in `.env` are fake lab test values.

## Architecture

```
                        127.0.0.1:9200 / :443
                                │
                        ┌───────▼────────┐   publish_net (bridge)
                        │    gateway     │   — gateway + port publish only
                        │  (socat relay) │
                        └───────┬────────┘
   lab_net (internal: true) ────┼───────────────────────────────────────
     │            │             │              │            │
┌────▼────┐ ┌─────▼─────┐ ┌─────▼─────┐  ┌─────▼────┐ ┌─────▼──────┐
│ victim  │ │wazuh.     │ │wazuh.     │  │ attacker │ │ workstation│
│ (agent, │ │manager    │ │indexer +  │  │ (Kali)   │ │ (clean     │
│ nginx,  │─▶│(SIEM,     │▶│dashboard) │  │          │ │  user)     │
│ Flask,  │ │ rules)    │ │           │  └──────────┘ └────────────┘
│ Suricata│ └─────┬─────┘ └───────────┘
└─────────┘       │ egress_net (bridge) — manager only (threat intel)
```

- **lab_net** `internal: true`: no egress. Indexer and dashboard live here only.
- **gateway**: because an internal network cannot publish ports, `socat` forwards
  `127.0.0.1:9200` (indexer) and `127.0.0.1:443` (dashboard) inward.
- **egress_net**: only `wazuh.manager` reaches the internet (threat-intel enrichment).

## Quick start

Requirements: Docker Desktop (macOS, Windows + WSL2, or Linux), ~10 GB free disk,
Python 3.13. Developed and tested on Apple Silicon/arm64; because the images are
multi-arch (amd64/arm64), it also runs on amd64 Windows/Linux.

```bash
cp .env.example .env          # lab test credentials
make up                       # generate certs, start the stack, wait for health
# Dashboard: https://127.0.0.1  (self-signed cert; admin / password from .env)

python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
make test-pipeline            # pipeline tests
make test-detections          # attack → detection tests

make up-hardened              # same lab, all fixes enabled
make test-hardening           # verify the attacks fail

make down                     # stop
```

## Scenarios

| # | Scenario | Attack | Detection (Wazuh) | MITRE | Report |
|---|----------|--------|-------------------|-------|--------|
| 1 | Network recon | `nmap -sS -sV` | 100110 — many Suricata alerts from a single source | T1046 | [01-recon.md](reports/01-recon.md) |
| 2 | SSH brute force + successful login | `hydra` | 100120 — successful login from the same source after brute force | T1110.001, T1078 | [02-bruteforce.md](reports/02-bruteforce.md) |
| 3 | SQL injection | `sqlmap` | 100130/100131 — sqlmap User-Agent and request burst | T1190 | [03-sqli.md](reports/03-sqli.md) |
| 4 | Web shell upload + use | upload + `curl ?cmd=` | 100140/100141/100142 — FIM + access-log correlation | T1505.003, T1059.004 | [04-webshell.md](reports/04-webshell.md) |

The report column links to each incident report. Each scenario's rule is under
`rules/wazuh/` (99xx, loaded after the built-ins); the parallel Sigma rule is under
`rules/sigma/`. Detections are proven by `tests/test_detections.py`; that the attacks
fail in hardened mode is verified by `tests/test_hardening.py`.

## Alert enrichment

Level ≥ 12 correlation alerts (100120, 100131, 100142) trigger a Wazuh integration
(`integrations/enricher/`): it enriches the source IP with threat intelligence
(ip-api.com, ported from cybermcp) and writes a Markdown report to
`reports/auto/<time>-<rule>.md`. **Fail-open:** the alert pipeline is never blocked.
**Privacy:** private/internal IPs are never sent to the external API; in the lab only
the simulated public Tor IP from `sim_ips.json` is queried (see below).

> **Simulation note.** Lab container IPs are private (172.x) and carry no meaning
> externally. To demonstrate enrichment, `sim_ips.json` maps the attacker's lab IP to
> a known public Tor exit-node IP **as a simulation**. No real personal data leaves
> the lab.

## Directory layout

```
victim/        victim image (SSH, nginx + Flask app, php-fpm, Suricata, Wazuh agent)
app/           deliberately vulnerable Flask app (SQLi + file upload) and unit tests
attacker/      Kali-based attacker; workstation/ is the clean user host
attacks/       scenario attack scripts
rules/wazuh/   custom Wazuh correlation rules (99xx, loaded after the built-ins)
rules/sigma/   platform-agnostic parallel Sigma rules
reports/       incident report for each scenario
tests/         attack→detection and hardening tests; pipeline tests
docs/          plan, architecture decision records (ADR)
```

## Why this project?

In cybersecurity, saying "I installed a tool" is easy; the hard part is showing how an
attack actually leaves a trace and how to turn that trace into an alert reliably. This
lab is a purple-team exercise where the blue-team side (detection engineering) and the
red-team side (running the attack) meet in the same reproducible environment. For me it
has three goals:

1. **Prove every detection.** A rule "working" is not enough; in every scenario I run
   the attack first and show with a test that the alert is really produced (TDD logic,
   adapted to a SOC). The rule's evasion paths and false positives are written out
   explicitly in the incident report.
2. **Understand the why.** Each scenario has a concept section and an incident report:
   how a SYN scan leaves a trace, why brute-force correlation is more valuable than
   single alerts, what the limit of log-based detection is (the POST body is not
   logged).
3. **Both break and fix.** The same codebase runs in both vulnerable and hardened mode;
   seeing the attack succeed first and then fail makes concrete why the fix works.

## Future work

- **Active response (automated response).** On a high-confidence alert like 100120,
  automatically block the attacker IP with `firewall-drop`. Planned but disabled in the
  MVP: automatic blocking destabilizes the test suite because it affects the other test
  scenarios that trigger the same alert (SQLi/web shell run from the attacker). A safe
  implementation requires binding the response to a separate/isolated rule.
- **POST-based SQLi and a WAF.** Since the access log does not log the POST body (see
  report 03), feed application-level logging or the logs of a WAF such as ModSecurity
  into Wazuh.
- **Low-and-slow attacks.** Additional correlation rules with longer windows for
  time-spread scanning/brute force.
- **Multi-node / production configuration** and custom dashboards on the dashboard.

## License / attribution

The configurations under `wazuh/` are adapted from
[wazuh/wazuh-docker](https://github.com/wazuh/wazuh-docker) v4.14.11 (GPLv2). There is
no separate LICENSE file in the repository.
