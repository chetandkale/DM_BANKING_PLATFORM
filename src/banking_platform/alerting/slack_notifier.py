"""M19 - Slack incident notification (Airflow ``on_failure_callback``).

Callbacks must never raise: a failing alert must not mask the original task failure.
"""

from __future__ import annotations

import logging
import os
from typing import Any

import requests

logger = logging.getLogger(__name__)
MAX_ERROR_CHARS = 1500


def build_slack_payload(context: dict[str, Any]) -> dict[str, Any]:
    ti = context["task_instance"]
    run_time = context.get("logical_date") or context.get("execution_date")
    error = str(context.get("exception"))[:MAX_ERROR_CHARS]
    return {
        "username": "Airflow Pipeline Watchdog",
        "icon_emoji": ":rotating_light:",
        "attachments": [
            {
                "color": "#DC2626",
                "title": f"Pipeline failure: {ti.dag_id}.{ti.task_id}",
                "text": f"Error: ```{error}```",
                "fields": [
                    {"title": "DAG", "value": ti.dag_id, "short": True},
                    {"title": "Task", "value": ti.task_id, "short": True},
                    {"title": "Logical date", "value": str(run_time), "short": False},
                    {"title": "Try", "value": str(ti.try_number), "short": True},
                    {"title": "Logs", "value": f"<{ti.log_url}|View Airflow logs>", "short": False},
                ],
            }
        ],
    }


def slack_alert_on_failure(context: dict[str, Any]) -> None:
    webhook_url = os.environ.get("SLACK_WEBHOOK_URL")
    if not webhook_url:
        logger.warning("SLACK_WEBHOOK_URL not set; skipping Slack alert")
        return
    try:
        resp = requests.post(webhook_url, json=build_slack_payload(context), timeout=10)
        resp.raise_for_status()
    except Exception:  # noqa: BLE001
        logger.exception("Failed to send Slack alert")
