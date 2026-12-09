import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

from anomaly import IsolationForestAnomalyDetector
from evaluate import evaluate_classifier_model, print_evaluation_summary
from preprocessing import preprocess_pipeline


@pytest.fixture
def sample_dataset(tmp_path):
    csv_path = tmp_path / "sample_features.csv"
    data = []
    labels = ["NORMAL"] * 20 + ["SUSPICIOUS"] * 10 + ["AI_ASSISTED"] * 10
    for i, label in enumerate(labels):
        data.append({
            "session_id": f"SES-{i:03d}",
            "student_id": f"STU-{i:03d}",
            "context_switch_count": 2 if label == "NORMAL" else 15,
            "copy_count": 0 if label == "NORMAL" else 5,
            "paste_count": 0 if label == "NORMAL" else 5,
            "search_count": 0 if label == "NORMAL" else 8,
            "label": label,
        })
    df = pd.DataFrame(data)
    df.to_csv(csv_path, index=False)
    return str(csv_path)


def test_supervised_classifiers_and_evaluator(sample_dataset):
    X_tr, X_te, y_tr, y_te, scaler, label_enc, feature_names = preprocess_pipeline(sample_dataset)

    models = {
        "lr": LogisticRegression(max_iter=1000, random_state=42),
        "rf": RandomForestClassifier(n_estimators=50, random_state=42),
        "xgb": XGBClassifier(eval_metric="mlogloss", random_state=42),
    }

    for name, model in models.items():
        model.fit(X_tr, y_tr)
        metrics = evaluate_classifier_model(model, X_te, y_te, label_enc)

        assert "accuracy" in metrics
        assert "precision_macro" in metrics
        assert "recall_macro" in metrics
        assert "f1_macro" in metrics
        assert "confusion_matrix" in metrics
        assert metrics["accuracy"] >= 0.70


def test_isolation_forest_anomaly_detector(sample_dataset):
    X_tr, X_te, y_tr, y_te, scaler, label_enc, feature_names = preprocess_pipeline(sample_dataset)

    detector = IsolationForestAnomalyDetector(contamination=0.15, random_state=42)
    detector.fit(X_tr)

    preds = detector.predict(X_te)
    risk_scores = detector.calculate_risk_score(X_te)

    assert len(preds) == len(X_te)
    assert len(risk_scores) == len(X_te)
    assert all(0.0 <= score <= 1.0 for score in risk_scores)



def test_anomaly_score_is_identical_alone_and_in_a_batch():
    import numpy as np
    from anomaly import IsolationForestAnomalyDetector

    training = np.random.default_rng(42).normal(size=(100, 2))
    detector = IsolationForestAnomalyDetector().fit(training)
    probe = np.array([[0.0, 0.0], [8.0, 8.0]])
    scores = detector.calculate_risk_score(probe)
    assert scores[0] < scores[1]
    assert np.isclose(scores[1], detector.calculate_risk_score(probe[1:])[0])
