"""M19 - PagerDuty Events API v2 paging for failures after all retries."""

from __future__ import annotations

import logging
import os
from typing import Any

import requests

logger = logging.getLogger(__name__)
EVENTS_URL = "https://events.pagerduty.com/v2/enqueue"


def build_pagerduty_event(context: dict[str, Any], routing_key: str) -> dict[str, Any]:
    ti = context["task_instance"]
    return {
        "routing_key": routing_key,
        "event_action": "trigger",
        # Same task + run => one incident, however many times the callback fires.
        "dedup_key": f"{ti.dag_id}.{ti.task_id}.{context.get('run_id', '')}",
        "payload": {
            "summary": f"Banking pipeline failure: {ti.dag_id}.{ti.task_id}",
            "source": "airflow",
            "severity": "critical",
            "component": ti.task_id,
            "group": ti.dag_id,
            "custom_details": {
                "exception": str(context.get("exception"))[:1000],
                "log_url": ti.log_url,
            },
        },
    }


def pagerduty_alert_on_failure(context: dict[str, Any]) -> None:
    routing_key = os.environ.get("PAGERDUTY_ROUTING_KEY")
    if not routing_key:
        logger.warning("PAGERDUTY_ROUTING_KEY not set; skipping page")
        return
    try:
        resp = requests.post(
            EVENTS_URL, json=build_pagerduty_event(context, routing_key), timeout=10
        )
        resp.raise_for_status()
    except Exception:  # noqa: BLE001
        logger.exception("Failed to page PagerDuty")
