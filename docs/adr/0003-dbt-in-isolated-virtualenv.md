# ADR-0003: Run dbt in an isolated virtualenv inside the Airflow image

- Status: Accepted
- Date: 2026-11-27

## Context
dbt-snowflake and Airflow pin conflicting transitive dependencies.

## Decision
Install dbt into /home/airflow/dbt_venv and invoke it via BashOperator.

## Consequences
No dependency conflicts; independent upgrades; slightly larger image.
