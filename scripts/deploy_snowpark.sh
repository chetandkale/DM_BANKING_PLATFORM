#!/usr/bin/env bash
# Upload Snowpark handler modules to @ML_CODE_STG and (re)create the procedures / UDF.
# Requires the Snowflake CLI (`snow`) and a connection name in $SNOWFLAKE_CONNECTION.
set -euo pipefail
cd "$(dirname "$0")/.."
CONN="${SNOWFLAKE_CONNECTION:?set SNOWFLAKE_CONNECTION to a snow CLI connection name}"
STAGE='@BANKING_DW.GOLD_ANALYTICS.ML_CODE_STG'

for f in \
  src/banking_platform/snowpark/aml_feature_store.py \
  snowpark/procedures/fraud_detection.py \
  snowpark/udfs/credit_risk.py; do
  snow stage copy "$f" "$STAGE" --overwrite -c "$CONN" --role BANKING_ML_ROLE
done

for sql in snowpark/sql/0[123]_*.sql; do
  echo ">> $sql"
  snow sql -c "$CONN" -f "$sql"
done
