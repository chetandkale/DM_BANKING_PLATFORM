# ADR-0001: ELT with Snowpipe + dbt

- Status: Accepted
- Date: 2026-11-27

## Context
We need near-real-time landing of OLTP data with transformations that are testable, reviewable and version-controlled.

## Decision
Land immutable Parquet in S3, ingest with auto-ingest Snowpipe into Bronze VARIANT tables, and transform with dbt (Silver/Gold) inside Snowflake.

## Consequences
Decoupled from OLTP; replayable; transformations are SQL in git. Costs: Snowpipe per-file overhead (mitigated by 15-minute micro-batches), eventual consistency (handled by a sensor).
