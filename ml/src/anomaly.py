import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from typing import Dict, Any, Union


class IsolationForestAnomalyDetector:
    """Unsupervised Isolation Forest anomaly detector for novel suspicious behavioral sessions."""

    def __init__(self, contamination: float = 0.15, random_state: int = 42):
        self.contamination = contamination
        self.random_state = random_state
        self.model = IsolationForest(
            contamination=self.contamination,
            random_state=self.random_state,
            n_estimators=100,
        )
        self.is_fitted = False

    def fit(self, X: Union[pd.DataFrame, np.ndarray]) -> "IsolationForestAnomalyDetector":
        """Fit Isolation Forest model on unlabelled feature vectors."""
        self.model.fit(X)
        self.is_fitted = True
        return self

    def predict(self, X: Union[pd.DataFrame, np.ndarray]) -> np.ndarray:
        """Predict anomaly labels: +1 for normal session, -1 for anomalous session."""
        if not self.is_fitted:
            raise RuntimeError("IsolationForest model is not fitted yet.")
        return self.model.predict(X)

    def decision_function(self, X: Union[pd.DataFrame, np.ndarray]) -> np.ndarray:
        """Raw anomaly score (lower values indicate more anomalous samples)."""
        if not self.is_fitted:
            raise RuntimeError("IsolationForest model is not fitted yet.")
        return self.model.decision_function(X)

    def calculate_risk_score(self, X: Union[pd.DataFrame, np.ndarray]) -> np.ndarray:
        """Invert Isolation Forest's fixed-range raw score for batch-independent ranking."""
        if not self.is_fitted:
            raise RuntimeError("IsolationForest model is not fitted yet.")
        return np.clip(-self.model.score_samples(X), 0.0, 1.0)

    def save(self, file_path: str) -> None:
        """Save model to disk using joblib."""
        joblib.dump(self, file_path)

    @classmethod
    def load(cls, file_path: str) -> "IsolationForestAnomalyDetector":
        """Load trained Isolation Forest detector from disk."""
        detector = joblib.load(file_path)
        return detector
