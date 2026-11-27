# ADR-0002: Key-pair authentication for all service principals

- Status: Accepted
- Date: 2026-11-27

## Context
Passwords/OAuth secrets for automation are rotated poorly and leak easily.

## Decision
SVC_DBT_TRANSFORMER and SVC_AIRFLOW_ORCHESTRATOR are TYPE=SERVICE users with RSA keys mounted from a secrets manager.

## Consequences
No shared passwords; keys are rotatable; CI writes the key to a 0600 temp file and deletes it.
