"""M15 - Vectorized credit-risk scoring UDF handler.

Fix vs. the source guide: a Snowflake *vectorized* Python UDF must be decorated with
``@vectorized(input=pandas.DataFrame)`` and receives ONE DataFrame whose columns are
the SQL arguments by position. The guide's per-argument ``pd.Series`` signature (with
no decorator) is a scalar-UDF shape and would be executed row by row.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

try:  # available only inside the Snowflake Python runtime
    from _snowflake import vectorized
except ImportError:  # local unit tests

    def vectorized(**_kwargs):  # noqa: ANN001, ANN201
        return lambda fn: fn


def score_credit_risk(
    gross_amount: pd.Series,
    avg_spend: pd.Series,
    large_flag: pd.Series,
    wire_count: pd.Series,
) -> pd.Series:
    """Return a 0..1 risk score from spend deviation, size flag and wire activity."""
    gross = gross_amount.astype(float).fillna(0.0)
    avg = avg_spend.astype(float).fillna(0.0)
    flag = large_flag.astype(float).fillna(0.0)
    wires = wire_count.astype(float).fillna(0.0)

    spend_deviation = (gross - avg) / np.maximum(avg, 1.0)
    raw = spend_deviation * 0.4 + flag * 0.3 + wires * 0.3
    return pd.Series(np.clip(raw, 0.0, 1.0), index=gross_amount.index)


@vectorized(input=pd.DataFrame)
def calculate_risk_batch(df: pd.DataFrame) -> pd.Series:
    return score_credit_risk(df[0], df[1], df[2], df[3])
