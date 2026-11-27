"""M18/M19 - SLA miss handling and the combined incident callback."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from banking_platform.alerting.pagerduty import pagerduty_alert_on_failure
from banking_platform.alerting.slack_notifier import slack_alert_on_failure

logger = logging.getLogger(__name__)

# Gold must be conformed within 30 min of settlement; alert at 25 min.
PIPELINE_SLA = timedelta(minutes=25)


def banking_sla_miss_callback(dag, task_list, blocking_task_list, slas, blocking_tis) -> None:  # noqa: ANN001
    """Airflow DAG-level ``sla_miss_callback``: log diagnostics for the audit trail."""
    logger.warning("=== AIRFLOW SLA BREACH DETECTED ===")
    logger.warning("DAG: %s", dag.dag_id)
    logger.warning("Tasks breaching SLA: %s", [t.task_id for t in slas])
    logger.warning("Blocking upstream tasks: %s", [ti.task_id for ti in blocking_tis])
    for sla in slas:
        logger.error(
            "SLA record: task=%s execution_date=%s timestamp=%s",
            sla.task_id,
            sla.execution_date,
            sla.timestamp,
        )


def incident_callback(context: dict[str, Any]) -> None:
    """Final-failure hook: notify Slack, then page on-call."""
    slack_alert_on_failure(context)
    pagerduty_alert_on_failure(context)
