"""M14 - Fraud detection stored-procedure handler (Isolation Forest).

Uploaded to ``@ML_CODE_STG`` and referenced by ``snowpark/sql/02_sp_detect_fraud.sql``.
Pure helpers (``train_and_score``) are unit-tested locally; ``detect_fraud_anomalies``
is the Snowflake entry point.

Fixes vs. the source guide
--------------------------
* The guide fitted the model on the *same* 1-hour slice it scored, so ~3 % of rows were
  flagged by construction. Here the model is fitted on a trailing ``train_days`` window
  and only the ``lookback_hours`` slice is scored.
* Overlapping 15-minute runs no longer re-insert the same alert (anti-join on TXN_ID).
* Uses DataFrame filters instead of an f-string SQL query.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

FEATURES = [
    "GROSS_TRANSACTION_AMOUNT",
    "TXN_COUNT_30D",
    "AVG_SPEND_30D",
    "WIRE_OUT_COUNT_30D",
    "LARGE_TXN_FLAG",
]
FEATURE_TABLE = "BANKING_DW.GOLD_ANALYTICS.AML_FEATURE_STORE"
ALERT_TABLE = "BANKING_DW.GOLD_ANALYTICS.FRAUD_ALERTS_QUEUE"
ALERT_CATEGORY = "ISOLATION_FOREST_ANOMALY"
MIN_TRAIN_ROWS = 100
CONTAMINATION = 0.03


def train_and_score(
    train_df: pd.DataFrame,
    score_df: pd.DataFrame,
    contamination: float = CONTAMINATION,
    random_state: int = 42,
) -> pd.DataFrame:
    """Fit on ``train_df`` and return the anomalous rows of ``score_df`` with RISK_SCORE."""
    model = IsolationForest(
        n_estimators=100, contamination=contamination, random_state=random_state
    )
    model.fit(train_df[FEATURES].fillna(0))

    x_score = score_df[FEATURES].fillna(0)
    scored = score_df.copy()
    scored["IS_ANOMALY"] = model.predict(x_score) == -1
    # decision_function: lower = more anomalous. Invert so a higher score = riskier.
    scored["RISK_SCORE"] = np.round(model.decision_function(x_score) * -1.0, 4)
    return scored[scored["IS_ANOMALY"]]


def detect_fraud_anomalies(session, lookback_hours: int, train_days: int = 30) -> str:  # noqa: ANN001
    from snowflake.snowpark.functions import col, current_timestamp, dateadd, lit

    lookback_hours, train_days = int(lookback_hours), int(train_days)
    features = session.table(FEATURE_TABLE)

    train_df = features.filter(
        col("EXECUTED_AT") >= dateadd("day", lit(-train_days), current_timestamp())
    ).to_pandas()
    score_df = features.filter(
        col("EXECUTED_AT") >= dateadd("hour", lit(-lookback_hours), current_timestamp())
    ).to_pandas()

    if score_df.empty:
        return "NO_RECENT_TRANSACTIONS_EVALUATED"
    if len(train_df) < MIN_TRAIN_ROWS:
        return f"SKIPPED: only {len(train_df)} training rows (< {MIN_TRAIN_ROWS})"

    flagged = train_and_score(train_df, score_df)
    if flagged.empty:
        return "SUCCESS: Zero anomalies detected in active window."

    existing = (
        session.table(ALERT_TABLE)
        .filter(col("TXN_ID").isin([str(t) for t in flagged["TRANSACTION_ID"]]))
        .select("TXN_ID")
        .to_pandas()["TXN_ID"]
    )
    new_alerts = flagged[~flagged["TRANSACTION_ID"].isin(existing)]
    if new_alerts.empty:
        return "SUCCESS: Anomalies already queued; nothing new to insert."

    out = new_alerts[
        ["TRANSACTION_ID", "CUSTOMER_ID", "GROSS_TRANSACTION_AMOUNT", "RISK_SCORE"]
    ].copy()
    out.columns = ["TXN_ID", "CUSTOMER_ID", "AMOUNT", "RISK_SCORE"]
    out["ALERT_CATEGORY"] = ALERT_CATEGORY

    session.create_dataframe(out).write.mode("append").save_as_table(
        ALERT_TABLE, column_order="name"
    )
    return f"SUCCESS: Flagged {len(out)} new high-risk transactions."
