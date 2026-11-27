# Contributing

## Workflow
1. Branch from `main`: `feat/<module>-<short-desc>` (e.g. `feat/m8-customer-360`).
2. `make install` once, then `make lint test dbt-parse` before pushing.
3. Open a PR using the template. CI must be green; governance paths need CODEOWNERS approval.
4. Squash-merge with a Conventional Commit title (`feat:`, `fix:`, `docs:`, `chore:`).

## Conventions
- **SQL (Snowflake/dbt):** lowercase keywords in dbt models, one CTE per concern, no `select *` in marts.
- **Idempotency:** infra scripts use `IF NOT EXISTS`; never `CREATE OR REPLACE` stateful objects.
- **Python:** typed, `ruff`-clean, no I/O at import time, secrets from env only.
- **Every dbt model** needs a description and at least one test on its key.
- **Every change to a module** updates `docs/module-map.md` if file locations move.

## Tests
- Unit: `make test` (no cloud access required).
- Integration: `make up && make test-integration` (needs Docker).
- dbt: `make dbt-parse` offline; `make dbt-build` against a dev Snowflake database.
