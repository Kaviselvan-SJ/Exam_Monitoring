from typing import Any, Dict, List
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.preprocessing import LabelEncoder


def evaluate_classifier_model(
    model: Any,
    X_test: np.ndarray,
    y_test: np.ndarray,
    label_encoder: LabelEncoder,
) -> Dict[str, Any]:
    """Calculate comprehensive evaluation metrics for a supervised classifier.
    
    Prioritizes Precision and Recall analysis to mitigate false accusations.
    """
    y_pred = model.predict(X_test)
    classes = list(label_encoder.classes_)

    # Predict probabilities for ROC-AUC
    try:
        y_proba = model.predict_proba(X_test)
        if len(classes) == 2:
            roc_auc = float(roc_auc_score(y_test, y_proba[:, 1]))
        else:
            roc_auc = float(roc_auc_score(y_test, y_proba, multi_class="ovr", average="weighted"))
    except Exception:
        roc_auc = 0.0

    acc = float(accuracy_score(y_test, y_pred))
    prec_macro = float(precision_score(y_test, y_pred, average="macro", zero_division=0))
    prec_weighted = float(precision_score(y_test, y_pred, average="weighted", zero_division=0))

    rec_macro = float(recall_score(y_test, y_pred, average="macro", zero_division=0))
    rec_weighted = float(recall_score(y_test, y_pred, average="weighted", zero_division=0))

    f1_macro = float(f1_score(y_test, y_pred, average="macro", zero_division=0))
    f1_weighted = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))

    cm = confusion_matrix(y_test, y_pred).tolist()
    class_report_str = classification_report(
        y_test, y_pred, target_names=classes, zero_division=0
    )

    metrics = {
        "accuracy": acc,
        "precision_macro": prec_macro,
        "precision_weighted": prec_weighted,
        "recall_macro": rec_macro,
        "recall_weighted": rec_weighted,
        "f1_macro": f1_macro,
        "f1_weighted": f1_weighted,
        "roc_auc_weighted": roc_auc,
        "confusion_matrix": cm,
        "classes": classes,
        "classification_report": class_report_str,
    }

    return metrics


def print_evaluation_summary(model_name: str, metrics: Dict[str, Any]) -> None:
    """Print readable evaluation report to console."""
    print(f"\n==================================================")
    print(f"       MODEL EVALUATION REPORT: {model_name.upper()}")
    print(f"==================================================")
    print(f"Accuracy         : {metrics['accuracy']:.4f}")
    print(f"Precision (Macro): {metrics['precision_macro']:.4f}")
    print(f"Recall (Macro)   : {metrics['recall_macro']:.4f}")
    print(f"F1-Score (Macro) : {metrics['f1_macro']:.4f}")
    print(f"ROC-AUC (Weighted): {metrics['roc_auc_weighted']:.4f}")
    print(f"\nPer-Class Classification Report:\n{metrics['classification_report']}")
    print(f"Confusion Matrix:\n{np.array(metrics['confusion_matrix'])}\n")
