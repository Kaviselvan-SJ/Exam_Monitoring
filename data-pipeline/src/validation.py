from typing import Tuple
import pandas as pd

REQUIRED_COLUMNS = ["event_id", "timestamp", "student_id", "session_id", "event_type", "source"]
ALLOWED_EVENT_TYPES = {
    "PROCESS_START", "PROCESS_STOP",
    "WINDOW_ACTIVE",
    "FILE_CREATE", "FILE_MODIFY", "FILE_DELETE", "FILE_RENAME",
    "CLIPBOARD_COPY", "CLIPBOARD_PASTE",
    "SEARCH_QUERY", "BROWSER_NAVIGATE", "EXTERNAL_SITE_VISIT"
}


def validate_raw_dataframe(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Validate event records in DataFrame against required fields and allowed event types.
    
    Returns:
        Tuple of (valid_dataframe, invalid_dataframe)
    """
    if df.empty:
        return df, pd.DataFrame(columns=REQUIRED_COLUMNS)

    # Check required columns presence
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        return pd.DataFrame(columns=df.columns), df

    # Mask for non-null required fields
    valid_mask = df[REQUIRED_COLUMNS].notnull().all(axis=1)

    # Check event_type against allowed set (case insensitive matching)
    valid_event_types = df["event_type"].astype(str).str.upper().isin(ALLOWED_EVENT_TYPES)
    valid_mask = valid_mask & valid_event_types

    valid_df = df[valid_mask].copy()
    invalid_df = df[~valid_mask].copy()

    return valid_df, invalid_df
