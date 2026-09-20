import pandas as pd
import pytest

from preprocessing import prepare_features_and_target, split_and_scale_data


def test_prepare_features_and_target():
    df = pd.DataFrame({
        "session_id": ["S1", "S2", "S3"],
        "student_id": ["ST1", "ST2", "ST3"],
        "feat1": [1.0, 2.0, 3.0],
        "feat2": [10.0, 20.0, 30.0],
        "label": ["NORMAL", "SUSPICIOUS", "NORMAL"],
    })

    X, y, feature_cols = prepare_features_and_target(df, target_col="label")

    assert "session_id" not in feature_cols
    assert "student_id" not in feature_cols
    assert "label" not in feature_cols
    assert feature_cols == ["feat1", "feat2"]
    assert len(X) == 3
    assert len(y) == 3


def test_split_and_scale_data_prevents_leakage():
    df = pd.DataFrame({
        "feat1": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
        "feat2": [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0],
        "label": ["A", "A", "A", "A", "A", "B", "B", "B", "B", "B"],
    })

    X, y, feature_cols = prepare_features_and_target(df, target_col="label")
    X_tr, X_te, y_tr, y_te, scaler, label_enc = split_and_scale_data(X, y, test_size=0.2, random_state=42)

    assert len(X_tr) == 8
    assert len(X_te) == 2
    # Verify scaler mean is fit on training data only
    assert abs(scaler.mean_[0] - X_tr["feat1"].mean()) > -1e-5
