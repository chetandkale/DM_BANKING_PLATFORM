# ADR-0004: Governance policies attached by a dbt run-operation

- Status: Accepted
- Date: 2026-11-27

## Context
dbt materializes dims as CREATE OR REPLACE TABLE, which drops masking/row-access policy associations, silently exposing PII.

## Decision
Define policies once in infra scripts; re-attach idempotently with macro apply_governance_policies after every dbt run (and in CI deploy).

## Consequences
PII protection survives rebuilds. Trade-off: protection has a short gap between rebuild and re-attach; closed for masking by a `post_hook` on each dimension (policy attached in the same statement batch as the rebuild); the macro remains the idempotent safety net and the only attachment path for the row access policy on the fact table.
