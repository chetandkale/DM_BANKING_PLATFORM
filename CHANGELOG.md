# Changelog

All notable changes follow [Keep a Changelog](https://keepachangelog.com) and SemVer.

## [2.4.0] - 2026-11-27
### Added
- Initial production-structured repository for the 24-module banking data pipeline
  (MySQL -> S3 -> Snowflake -> dbt -> Snowpark -> Airflow) with governance and CI/CD.
- Bronze tables/pipes for accounts and customers, FRAUD_ALERTS_QUEUE DDL, governance
  attachment macro, reconciliation test, and CI/CD workflows.
### Changed
- See `docs/guide-deviations.md` for every correction made to the source implementation guide.
