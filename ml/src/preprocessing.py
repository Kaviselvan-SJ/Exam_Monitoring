import os
from typing import List, Tuple
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler


IGNORE_COLUMNS = ["session_id", "student_id"]


def load_dataset(data_path: str) -> pd.DataFrame:
    """Load session feature dataset from CSV."""
    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Feature dataset not found at: {data_path}")
    return pd.read_csv(data_path)


def prepare_features_and_target(
    df: pd.DataFrame, target_col: str = "label"
) -> Tuple[pd.DataFrame, pd.Series, List[str]]:
    """Separate feature matrix X and target vector y."""
    if target_col not in df.columns:
        raise ValueError(f"Target column '{target_col}' not found in dataset columns: {list(df.columns)}")

    feature_cols = [col for col in df.columns if col not in IGNORE_COLUMNS and col != target_col]
    X = df[feature_cols].copy()
    y = df[target_col].copy()

    # Fill any missing values with 0.0
    X = X.fillna(0.0)

    return X, y, feature_cols


def split_and_scale_data(
    X: pd.DataFrame,
    y: pd.Series,
    test_size: float = 0.2,
    random_state: int = 42,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, StandardScaler, LabelEncoder]:
    """Perform stratified train/test split and fit StandardScaler on training set only.
    
    Prevents data leakage by ensuring the scaler is fit ONLY on the training split.
    """
    label_encoder = LabelEncoder()
    y_encoded = pd.Series(label_encoder.fit_transform(y), index=y.index)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y_encoded,
        test_size=test_size,
        random_state=random_state,
        stratify=y_encoded,
    )

    scaler = StandardScaler()
    X_train_scaled = pd.DataFrame(scaler.fit_transform(X_train), columns=X.columns, index=X_train.index)
    X_test_scaled = pd.DataFrame(scaler.transform(X_test), columns=X.columns, index=X_test.index)

    return X_train_scaled, X_test_scaled, y_train, y_test, scaler, label_encoder


def preprocess_pipeline(
    data_path: str,
    target_col: str = "label",
    test_size: float = 0.2,
    random_state: int = 42,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, StandardScaler, LabelEncoder, List[str]]:
    """End-to-end data loading, splitting, and preprocessing pipeline."""
    df = load_dataset(data_path)
    X, y, feature_names = prepare_features_and_target(df, target_col=target_col)
    X_train, X_test, y_train, y_test, scaler, label_encoder = split_and_scale_data(
        X, y, test_size=test_size, random_state=random_state
    )
    return X_train, X_test, y_train, y_test, scaler, label_encoder, feature_names
