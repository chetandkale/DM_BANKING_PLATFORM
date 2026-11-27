import credit_risk as cr
import pandas as pd
import pytest


def _s(*v):
    return pd.Series(v, dtype=float)


def test_scores_are_clipped_to_unit_interval():
    out = cr.score_credit_risk(_s(1e6, 0, 100), _s(10, 100, 100), _s(1, 0, 0), _s(9, 0, 0))
    assert out.between(0.0, 1.0).all()
    assert out.iloc[0] == 1.0
    assert out.iloc[1] == 0.0


def test_known_value():
    # deviation = (200-100)/100 = 1.0 -> 0.4 ; flag 1 -> 0.3 ; wires 0 -> raw 0.7
    out = cr.score_credit_risk(_s(200), _s(100), _s(1), _s(0))
    assert out.iloc[0] == pytest.approx(0.7)


def test_nulls_are_treated_as_zero_and_index_preserved():
    idx = [10, 11]
    out = cr.score_credit_risk(
        pd.Series([None, 50.0], index=idx),
        pd.Series([None, 50.0], index=idx),
        pd.Series([None, 0.0], index=idx),
        pd.Series([None, 0.0], index=idx),
    )
    assert list(out.index) == idx
    assert out.notna().all()


def test_vectorized_entrypoint_takes_positional_dataframe():
    df = pd.DataFrame({0: [200.0], 1: [100.0], 2: [1.0], 3: [0.0]})
    assert cr.calculate_risk_batch(df).iloc[0] == pytest.approx(0.7)
