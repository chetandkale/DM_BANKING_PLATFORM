"""M13 - In-database AML feature store (Snowpark).

Fix vs. the source guide: its window had no frame, so "30-day" features were really
all-time cumulative values. Here the frame is a genuine trailing 30-day RANGE over
the transaction epoch (seconds), which Snowflake supports for numeric ORDER BY keys.
"""

from __future__ import annotations

from typing import Any

SOURCE_TABLE = "BANKING_DW.GOLD_ANALYTICS.FCT_DAILY_TRANSACTIONS"
TARGET_TABLE = "BANKING_DW.GOLD_ANALYTICS.AML_FEATURE_STORE"
WINDOW_DAYS = 30
WINDOW_SECONDS = WINDOW_DAYS * 24 * 60 * 60
LARGE_TXN_THRESHOLD = 10_000.00

FEATURE_COLUMNS = [
    "GROSS_TRANSACTION_AMOUNT",
    "TXN_COUNT_30D",
    "AVG_SPEND_30D",
    "WIRE_OUT_COUNT_30D",
    "LARGE_TXN_FLAG",
]


def generate_aml_features(session: Any) -> int:
    """Rebuild the feature store from the Gold fact table; returns the row count."""
    from snowflake.snowpark.functions import (
        avg,
        call_builtin,
        col,
        count,
        lit,
        when,
    )
    from snowflake.snowpark.functions import round as sf_round
    from snowflake.snowpark.functions import sum as sf_sum
    from snowflake.snowpark.window import Window

    facts = session.table(SOURCE_TABLE).with_column(
        "EXECUTED_EPOCH_S", call_builtin("DATE_PART", lit("epoch_second"), col("EXECUTED_AT"))
    )

    trailing_30d = (
        Window.partition_by("CUSTOMER_ID")
        .order_by("EXECUTED_EPOCH_S")
        .range_between(-WINDOW_SECONDS, Window.CURRENT_ROW)
    )

    features = facts.select(
        col("TRANSACTION_ID"),
        col("ACCOUNT_ID"),
        col("CUSTOMER_ID"),
        col("EXECUTED_AT"),
        col("GROSS_TRANSACTION_AMOUNT"),
        col("CHANNEL"),
        # Feature 1: transaction velocity
        count(col("TRANSACTION_ID")).over(trailing_30d).alias("TXN_COUNT_30D"),
        # Feature 2: trailing average spend
        sf_round(avg(col("GROSS_TRANSACTION_AMOUNT")).over(trailing_30d), 2).alias("AVG_SPEND_30D"),
        # Feature 3: outbound wire frequency
        sf_sum(when(col("TRANSACTION_TYPE") == "WIRE_OUT", lit(1)).otherwise(lit(0)))
        .over(trailing_30d)
        .alias("WIRE_OUT_COUNT_30D"),
        # Feature 4: large-transaction indicator
        when(col("GROSS_TRANSACTION_AMOUNT") > LARGE_TXN_THRESHOLD, lit(1.0))
        .otherwise(lit(0.0))
        .alias("LARGE_TXN_FLAG"),
    )

    features.write.mode("overwrite").save_as_table(TARGET_TABLE)
    return session.table(TARGET_TABLE).count()
