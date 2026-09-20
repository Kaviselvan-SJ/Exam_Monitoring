# Module 7: Machine Learning Behavioral Integrity Detection

An end-to-end Machine Learning Detection module combining supervised classification models and unsupervised anomaly detection to identify cheating, AI assistance, and anomalous session behaviors.

---

## 🎯 Model Architecture & Strategy

1. **Supervised Behavioral Classification**:
   - **Logistic Regression**: Linear baseline model.
   - **Random Forest**: Ensemble of decision trees capturing non-linear interactions.
   - **XGBoost**: Gradient boosted trees for optimal accuracy and boundary separation.

2. **Unsupervised Anomaly Detection**:
   - **Isolation Forest**: Identifies zero-day or novel suspicious behaviors that do not fit historical training patterns.

3. **Academic Integrity Protection (Precision Emphasis)**:
   - False accusations carry severe consequences for students. The evaluation and model selection framework prioritizes **Precision and Recall** over plain accuracy to minimize false positive flags.

---

## 🏗️ Directory Structure

```
ml/
├── src/
│   ├── preprocessing.py   # Stratified splitting, StandardScaler (fit on train set only)
│   ├── train.py           # Model training, CV evaluation, & artifact serialization
│   ├── anomaly.py         # Isolation Forest anomaly detector & risk scoring
│   ├── evaluate.py        # Comprehensive evaluation metrics (Precision, Recall, F1, ROC-AUC, CM)
│   └── inference.py       # Real-time inference engine scoring session feature vectors
├── models/                # Serialized model artifacts (.pkl, .json)
├── reports/               # Metrics evaluation summaries (metrics.json)
└── tests/                 # Unit test suite
```

---

## 🚀 Model Training CLI

Run model training and selection on feature dataset:

```powershell
python ml/src/train.py --data-path data/features/synthetic_session_features.csv
```

### Generated Artifacts (`ml/models/`):
- `best_model.pkl`: Best supervised classifier artifact
- `isolation_forest.pkl`: Isolation Forest anomaly detector artifact
- `preprocessor.pkl`: Scaler object fitted on training split
- `label_encoder.pkl`: Label encoder object
- `feature_names.json`: Schema feature names list

---

## ⚡ Real-Time Inference CLI

Score any session feature vector in real-time:

```powershell
python ml/src/inference.py --data-path data/features/synthetic_session_features.csv --session-id SYN-SES-0001
```

---

## 🧪 Running Unit Tests

Run unit tests across `ml/tests/`:

```powershell
python -m pytest ml/tests/ -v
```
