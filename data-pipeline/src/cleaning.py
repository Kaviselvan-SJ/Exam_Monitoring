import pandas as pd


def clean_events_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and normalize raw event DataFrame.
    
    Steps:
    1. Drop duplicates by event_id (keep first).
    2. Convert timestamp column to UTC datetime.
    3. Drop records with unparseable timestamps.
    4. Normalize event_type strings.
    5. Sort by session_id and timestamp.
    """
    if df.empty:
        return df

    cleaned = df.copy()

    # 1. Deduplicate by event_id
    if "event_id" in cleaned.columns:
        cleaned = cleaned.drop_duplicates(subset=["event_id"], keep="first")

    # 2. Timestamp normalization
    if "timestamp" in cleaned.columns:
        cleaned["timestamp_dt"] = pd.to_datetime(cleaned["timestamp"], format="ISO8601", errors="coerce", utc=True)

        # Drop rows with NaT timestamps
        cleaned = cleaned.dropna(subset=["timestamp_dt"])
        # Format standardized ISO 8601 timestamp string
        cleaned["timestamp"] = cleaned["timestamp_dt"].dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")

    # 3. Normalize event_type
    if "event_type" in cleaned.columns:
        cleaned["event_type"] = cleaned["event_type"].astype(str).str.upper()

    # 4. Ensure data column is dict
    if "data" in cleaned.columns:
        cleaned["data"] = cleaned["data"].apply(lambda d: d if isinstance(d, dict) else {})

    # 5. Sort chronologically per session
    if "session_id" in cleaned.columns and "timestamp_dt" in cleaned.columns:
        cleaned = cleaned.sort_values(by=["session_id", "timestamp_dt"]).reset_index(drop=True)

    return cleaned
