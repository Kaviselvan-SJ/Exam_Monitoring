# Behavioral classification and anomaly detection

The API loads [the packaged artifacts](models/) at startup. See the [benchmark results and reproduction commands](../README.md#machine-learning-model) for the evaluation of the current Random Forest. Its four labels describe synthetic activity profiles. Real-world performance has yet to be measured.

## Training and evaluation

- [benchmark.py](src/benchmark.py) adapts generated event streams to the online clients and extracts features using the same cleaning and feature functions as the API. Its default seed is 2026.
- [train.py](src/train.py) with `--online` requires a distinct session ID per row, a student ID, a label, and the six columns listed in [feature_names.json](models/feature_names.json). The general training mode supports other feature tables and falls back to stratified row splits when student IDs are absent.
- The training pipeline fits the standard scaler and label encoder on training data. It compares logistic regression, Random Forest, and XGBoost on validation data using macro precision followed by macro F1. Only the selected classifier receives a held-out evaluation.
- [metrics.json](reports/metrics.json) records the dataset checksum, split sizes, majority-class baseline, class order, and per-class results. Confusion matrix rows are true labels and columns are predicted labels.
- [anomaly.py](src/anomaly.py) fits an Isolation Forest on the training partition. A higher inverted sample score indicates a more unusual feature combination. This score has no interpretation as a probability of misconduct.

## Using the artifacts

Keep `best_model.pkl`, `preprocessor.pkl`, `label_encoder.pkl`, `isolation_forest.pkl`, and `feature_names.json` together. [inference.py](src/inference.py) computes the model version from all five files. Load trusted artifacts with the scikit-learn version in [requirements.txt](requirements.txt).

The standalone inference command computes a 70% classifier and 30% anomaly index. The [API analysis service](../backend/app/services/analysis_service.py) passes the probabilities and anomaly score to the [risk engine](../risk_engine/src/scoring.py) for the faculty dashboard's composite score. A session with no usable evidence receives no model prediction.

Run the tests from the repository root after installing the backend requirements.

```powershell
python -m pytest ml/tests risk_engine/tests tests/test_review_evidence.py -q
```
