from banking_platform.snowpark import aml_feature_store as aml


def test_window_is_a_real_30_day_frame():
    assert aml.WINDOW_SECONDS == 30 * 86400


def test_fraud_and_feature_columns_stay_in_sync():
    import fraud_detection

    assert fraud_detection.FEATURES == aml.FEATURE_COLUMNS
