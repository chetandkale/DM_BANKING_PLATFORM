import fraud_detection as fd
import numpy as np
import pandas as pd


def _frame(n, seed=0, outliers=0):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame(
        {
            "TRANSACTION_ID": [f"t{seed}-{i}" for i in range(n)],
            "CUSTOMER_ID": "c1",
            "GROSS_TRANSACTION_AMOUNT": rng.normal(100, 10, n),
            "TXN_COUNT_30D": rng.integers(5, 15, n),
            "AVG_SPEND_30D": rng.normal(100, 5, n),
            "WIRE_OUT_COUNT_30D": 0,
            "LARGE_TXN_FLAG": 0.0,
        }
    )
    if outliers:
        df.loc[: outliers - 1, "GROSS_TRANSACTION_AMOUNT"] = 90_000
        df.loc[: outliers - 1, "LARGE_TXN_FLAG"] = 1.0
        df.loc[: outliers - 1, "WIRE_OUT_COUNT_30D"] = 12
    return df


def test_flags_obvious_outliers_not_scored_in_training():
    train = _frame(500, seed=1)
    score = _frame(50, seed=2, outliers=3)
    flagged = fd.train_and_score(train, score)
    assert {"t2-0", "t2-1", "t2-2"} <= set(flagged["TRANSACTION_ID"])
    assert flagged["RISK_SCORE"].gt(0).all()


def test_clean_scoring_slice_is_not_force_flagged_at_contamination_rate():
    # The source guide fitted and scored the same slice, so ~3% were always flagged.
    train = _frame(500, seed=1)
    score = _frame(200, seed=3)
    flagged = fd.train_and_score(train, score)
    assert len(flagged) <= 0.06 * len(score)


def test_missing_features_are_filled_not_crashing():
    train = _frame(300, seed=1)
    score = _frame(10, seed=4)
    score.loc[0, "AVG_SPEND_30D"] = np.nan
    fd.train_and_score(train, score)
