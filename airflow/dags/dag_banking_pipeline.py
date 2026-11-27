"""M17 - Master banking pipeline DAG (runs every 15 minutes).

extract -> (any data?) -> wait for Snowpipe -> dbt run -> dbt test -> governance -> fraud ML

Fixes vs. the source guide
--------------------------
* The extract task now calls the real extractor (the guide used a placeholder lambda).
* Added a Snowpipe load sensor so dbt never reads half-ingested Bronze data.
* ``dbt test`` gates the fraud task: a failed assertion halts promotion (runbook).
* ``schedule`` replaces the deprecated ``schedule_interval``; ``sla_miss_callback`` is a
  DAG argument (it is ignored inside ``default_args``); SQLExecuteQueryOperator replaces
  the deprecated SnowflakeOperator; dbt runs from an isolated virtualenv.
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta

from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator, ShortCircuitOperator
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
from airflow.sensors.python import PythonSensor

from airflow import DAG
from banking_platform.alerting.sla_watchdog import (
    PIPELINE_SLA,
    banking_sla_miss_callback,
    incident_callback,
)
from banking_platform.ingestion.extract_ledger_to_s3 import NO_DATA, extract_ledger_slice

SNOWFLAKE_CONN_ID = os.environ.get("SNOWFLAKE_CONN_ID", "snowflake_banking_prod")
DBT_DIR = os.environ.get("DBT_PROJECT_DIR", "/opt/airflow/dbt/banking_analytics")
DBT_BIN = os.environ.get("DBT_BIN", "/home/airflow/dbt_venv/bin/dbt")
DBT_TARGET = os.environ.get("DBT_TARGET", "prod")
ALERT_EMAILS = [e for e in os.environ.get("ALERT_EMAILS", "").split(",") if e]

BRONZE_TABLES = {
    "transactions": "RAW_TRANSACTIONS",
    "accounts": "RAW_ACCOUNTS",
    "customers": "RAW_CUSTOMERS",
}

default_args = {
    "owner": "banking_data_team",
    "depends_on_past": False,
    "email": ALERT_EMAILS,
    "email_on_failure": bool(ALERT_EMAILS),
    "retries": 3,
    "retry_delay": timedelta(minutes=2),
    "retry_exponential_backoff": True,
    "max_retry_delay": timedelta(minutes=10),
    "on_failure_callback": incident_callback,
}


def extract(data_interval_start, data_interval_end, **_):
    """Extract every table for this interval. Returns ``{table: s3_uri | NO_DATA}``."""
    return extract_ledger_slice(data_interval_start, data_interval_end)


def has_new_data(ti, **_) -> bool:
    results = ti.xcom_pull(task_ids="extract_ledger_to_s3") or {}
    return any(uri != NO_DATA for uri in results.values())


def snowpipe_loaded(ti, **_) -> bool:
    """True once every file written by this run appears as Loaded in COPY_HISTORY."""
    from airflow.providers.snowflake.hooks.snowflake import SnowflakeHook

    results = ti.xcom_pull(task_ids="extract_ledger_to_s3") or {}
    hook = SnowflakeHook(snowflake_conn_id=SNOWFLAKE_CONN_ID)
    for table, uri in results.items():
        if uri == NO_DATA:
            continue
        file_suffix = uri.split("/banking_raw/", 1)[1]
        rows = hook.get_first(
            "SELECT COUNT(*) FROM TABLE(BANKING_DW.INFORMATION_SCHEMA.COPY_HISTORY("
            "TABLE_NAME => %(tbl)s, START_TIME => DATEADD('hour', -6, CURRENT_TIMESTAMP()))) "
            "WHERE ENDSWITH(FILE_NAME, %(suffix)s) AND STATUS = 'Loaded'",
            parameters={
                "tbl": f"BANKING_DW.BRONZE_LANDING.{BRONZE_TABLES[table]}",
                "suffix": file_suffix,
            },
        )
        if not rows or rows[0] < 1:
            return False
    return True


with DAG(
    dag_id="banking_ledger_pipeline_master",
    description="MySQL -> S3 -> Snowpipe -> dbt -> Snowpark fraud ML",
    default_args=default_args,
    schedule="*/15 * * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,  # use the backfill runbook for historical recovery
    max_active_runs=1,
    dagrun_timeout=timedelta(minutes=14),
    sla_miss_callback=banking_sla_miss_callback,
    tags=["banking", "snowflake", "dbt", "snowpark"],
    doc_md=__doc__,
) as dag:
    extract_task = PythonOperator(
        task_id="extract_ledger_to_s3",
        python_callable=extract,
        sla=PIPELINE_SLA,
    )

    any_data = ShortCircuitOperator(task_id="has_new_data", python_callable=has_new_data)

    wait_for_snowpipe = PythonSensor(
        task_id="wait_for_snowpipe_load",
        python_callable=snowpipe_loaded,
        mode="reschedule",
        poke_interval=15,
        timeout=600,
        soft_fail=False,
    )

    dbt_run = BashOperator(
        task_id="run_dbt_medallion_models",
        bash_command=(
            f"cd {DBT_DIR} && {DBT_BIN} run --target {DBT_TARGET} "
            "--select staging intermediate marts"
        ),
        sla=PIPELINE_SLA,
    )

    dbt_test = BashOperator(
        task_id="test_dbt_integrity_assertions",
        bash_command=f"cd {DBT_DIR} && {DBT_BIN} test --target {DBT_TARGET}",
    )

    apply_governance = BashOperator(
        task_id="apply_governance_policies",
        bash_command=(
            f"cd {DBT_DIR} && {DBT_BIN} run-operation "
            f"apply_governance_policies --target {DBT_TARGET}"
        ),
    )

    build_features = SQLExecuteQueryOperator(
        task_id="refresh_aml_feature_store",
        conn_id=SNOWFLAKE_CONN_ID,
        sql="CALL BANKING_DW.GOLD_ANALYTICS.SP_REFRESH_AML_FEATURES();",
    )

    detect_fraud = SQLExecuteQueryOperator(
        task_id="execute_snowpark_fraud_ml",
        conn_id=SNOWFLAKE_CONN_ID,
        sql="CALL BANKING_DW.GOLD_ANALYTICS.SP_DETECT_FRAUD_TRANSACTIONS(1, 30);",
    )

    (
        extract_task
        >> any_data
        >> wait_for_snowpipe
        >> dbt_run
        >> dbt_test
        >> apply_governance
        >> build_features
        >> detect_fraud
    )
