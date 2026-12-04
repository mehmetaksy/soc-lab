"""Unit tests for the Wazuh indexer search helper (no running stack needed)."""

from datetime import datetime, timezone

from wazuh_client import build_query


def test_search_ignores_alerts_before_since() -> None:
    since = datetime(2026, 11, 1, 12, 0, tzinfo=timezone.utc)
    q = build_query("5715", since, None)
    rng = q["query"]["bool"]["filter"][1]["range"]["timestamp"]
    assert rng["gte"] == since.isoformat()
    assert q["query"]["bool"]["filter"][0] == {"term": {"rule.id": "5715"}}


def test_build_query_appends_extra_filter() -> None:
    since = datetime(2026, 11, 1, 12, 0, tzinfo=timezone.utc)
    extra = {"term": {"agent.name": "victim"}}
    q = build_query("5715", since, extra)
    assert q["query"]["bool"]["filter"][2] == extra
    assert len(build_query("5715", since, None)["query"]["bool"]["filter"]) == 2
