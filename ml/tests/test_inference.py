import os
import pytest
import pandas as pd

from train import train_and_select_best_model
from inference import BehavioralInferenceEngine, load_session_row


def test_session_lookup_never_falls_back_to_someone_else(tmp_path):
    csv = tmp_path / "sessions.csv"
    csv.write_text("session_id,copy_count\n001,2\n002,3\n002,4\n")
    assert load_session_row(csv, "001")["copy_count"] == 2
    for identifier in ("002", "003"):
        with pytest.raises(ValueError, match="exactly one"):
            load_session_row(csv, identifier)


@pytest.fixture
def trained_models_setup(tmp_path):
    csv_path = tmp_path / "sample_features.csv"
    model_dir = tmp_path / "models"
    report_dir = tmp_path / "reports"

    data = []
    labels = ["NORMAL"] * 25 + ["NORMAL_WITH_REFERENCE"] * 20 + ["SUSPICIOUS"] * 15 + ["AI_ASSISTED"] * 15
    for i, label in enumerate(labels):
        data.append({
            "session_id": f"SES-{i:03d}",
            "student_id": f"STU-{i:03d}",
            "context_switch_count": 2 if "NORMAL" in label else 15,
            "copy_count": 0 if "NORMAL" in label else 6,
            "paste_count": 0 if "NORMAL" in label else 6,
            "search_count": 0 if "NORMAL" in label else 10,
            "rapid_copy_paste_count": 0 if "NORMAL" in label else 5,
            "label": label,
        })
    df = pd.DataFrame(data)
    df.to_csv(csv_path, index=False)

    train_and_select_best_model(
        data_path=str(csv_path),
        output_model_dir=str(model_dir),
        output_report_dir=str(report_dir),
    )

    return str(model_dir), str(csv_path)


def test_inference_engine(trained_models_setup):
    model_dir, csv_path = trained_models_setup
    engine = BehavioralInferenceEngine(model_dir=model_dir)

    df_sample = pd.read_csv(csv_path)
    sample_dict = df_sample.iloc[0].to_dict()

    result = engine.predict_session(sample_dict)

    assert "predicted_label" in result
    assert "probabilities" in result
    assert "anomaly_risk_score" in result
    assert "composite_risk_score" in result
    assert "is_flagged" in result
    assert result["predicted_label"] in ["NORMAL", "NORMAL_WITH_REFERENCE", "SUSPICIOUS", "AI_ASSISTED"]
    assert sum(result["probabilities"].values()) == pytest.approx(1.0)
    assert result == BehavioralInferenceEngine(model_dir).predict_session(sample_dict)
    with pytest.raises(ValueError, match="No recognized"):
        engine.predict_session({"student_id": "missing-data"})
    with pytest.raises(ValueError, match="exactly one"):
        engine.predict_session(df_sample.iloc[:0])
