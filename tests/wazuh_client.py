"""Search Wazuh alerts in the indexer; used by the detection tests."""

import time
from datetime import datetime

import requests

from labenv import read_env

INDEXER_URL = "https://127.0.0.1:9200"
ALERTS_INDEX = "wazuh-alerts-*"
POLL_INTERVAL_S = 5


def build_query(rule_id: str, since: datetime, extra_query: dict | None) -> dict:
    """Query for alerts of one rule at or after `since` (newest first).

    The time filter is what keeps re-runs honest: alerts left over from an
    earlier run are older than this run's `since`, so they never match.
    """
    filters: list[dict] = [
        {"term": {"rule.id": rule_id}},
        {"range": {"timestamp": {"gte": since.isoformat()}}},
    ]
    if extra_query is not None:
        filters.append(extra_query)
    return {
        "query": {"bool": {"filter": filters}},
        "sort": [{"timestamp": {"order": "desc"}}],
        "size": 50,
    }


def search_alerts(
    rule_id: str,
    since: datetime,
    timeout_s: int = 90,
    extra_query: dict | None = None,
) -> list[dict]:
    """Poll the indexer until matching alerts appear or `timeout_s` passes.

    Returns the alerts' `_source` documents, newest first; an empty list
    means nothing matched in time. Alerts take a few seconds to travel
    agent -> manager -> filebeat -> indexer, hence the polling.
    """
    env = read_env()
    auth = (env["INDEXER_USERNAME"], env["INDEXER_PASSWORD"])
    query = build_query(rule_id, since, extra_query)
    deadline = time.monotonic() + timeout_s
    while True:
        r = requests.post(
            f"{INDEXER_URL}/{ALERTS_INDEX}/_search",
            json=query, auth=auth, verify=False, timeout=10,
        )
        r.raise_for_status()
        hits = [h["_source"] for h in r.json()["hits"]["hits"]]
        if hits or time.monotonic() >= deadline:
            return hits
        time.sleep(POLL_INTERVAL_S)
