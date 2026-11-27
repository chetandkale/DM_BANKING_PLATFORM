#!/usr/bin/env bash
# Run infra/snowflake scripts in order. Required env: SNOWFLAKE_CONNECTION, AWS_ROLE_ARN,
# DATA_LAKE_BUCKET, CREDIT_QUOTA, RSA_PUBLIC_KEY_DBT, RSA_PUBLIC_KEY_AIRFLOW.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${SNOWFLAKE_CONNECTION:?}" "${AWS_ROLE_ARN:?}" "${DATA_LAKE_BUCKET:?}" "${CREDIT_QUOTA:?}"
: "${RSA_PUBLIC_KEY_DBT:?}" "${RSA_PUBLIC_KEY_AIRFLOW:?}"

for f in infra/snowflake/0*.sql; do
  echo ">> $f"
  snow sql -c "$SNOWFLAKE_CONNECTION" -f "$f" \
    -D "aws_role_arn=$AWS_ROLE_ARN" \
    -D "data_lake_bucket=$DATA_LAKE_BUCKET" \
    -D "credit_quota=$CREDIT_QUOTA" \
    -D "rsa_public_key_dbt=$RSA_PUBLIC_KEY_DBT" \
    -D "rsa_public_key_airflow=$RSA_PUBLIC_KEY_AIRFLOW"
done
