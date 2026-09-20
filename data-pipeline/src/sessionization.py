from typing import Dict, List, Generator, Tuple
import pandas as pd


def group_events_by_session(df: pd.DataFrame) -> Generator[Tuple[str, pd.DataFrame], None, None]:
    """Generator yielding (session_id, session_events_df) ordered chronologically."""
    if df.empty or "session_id" not in df.columns:
        return

    grouped = df.groupby("session_id", sort=False)
    for session_id, group in grouped:
        if "timestamp_dt" in group.columns:
            group = group.sort_values(by="timestamp_dt")
        yield str(session_id), group


def get_session_summary(session_df: pd.DataFrame) -> Dict[str, str]:
    """Extract baseline summary metadata for a single session dataframe."""
    if session_df.empty:
        return {}

    first_row = session_df.iloc[0]
    last_row = session_df.iloc[-1]

    return {
        "session_id": str(first_row.get("session_id", "")),
        "student_id": str(first_row.get("student_id", "")),
        "start_timestamp": str(first_row.get("timestamp", "")),
        "end_timestamp": str(last_row.get("timestamp", "")),
        "total_events": len(session_df),
    }
