# Security policy

This repository handles banking-grade data patterns (PII masking, row-level security, key-pair auth).

## Reporting a vulnerability
Do **not** open a public issue. Use GitHub's *Report a vulnerability* (Security tab -> Advisories)
or email the maintainers listed in `.github/CODEOWNERS`. Expect an acknowledgement within 3 business days.

## Ground rules for contributors
- Never commit secrets, private keys (`*.p8`, `*.pem`), real account IDs, ARNs, hostnames or customer data.
  `gitleaks` runs in pre-commit and CI.
- Authentication to Snowflake is **key-pair only** for service principals; no passwords in config.
- Governance changes (masking, row access, RBAC) require review from the security owner (CODEOWNERS).
- Sample data in `infra/mysql/02_seed_data.sql` is synthetic and must never be applied to production.
