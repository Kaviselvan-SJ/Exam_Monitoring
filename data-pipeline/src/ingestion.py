import json
import os
from typing import List, Union
import pandas as pd


def load_raw_jsonl(path_or_paths: Union[str, List[str]]) -> pd.DataFrame:
    """Load raw telemetry event records from one or multiple JSONL log files.
    
    Args:
        path_or_paths: Absolute file path, list of file paths, or directory path containing JSONL logs.
        
    Returns:
        pd.DataFrame containing raw event records.
    """
    files_to_read = []
    
    if isinstance(path_or_paths, str):
        if os.path.isdir(path_or_paths):
            for root, _, files in os.walk(path_or_paths):
                for f in files:
                    if f.endswith(".jsonl") or f.endswith(".json"):
                        files_to_read.append(os.path.join(root, f))
        elif os.path.isfile(path_or_paths):
            files_to_read.append(path_or_paths)
    elif isinstance(path_or_paths, list):
        files_to_read = [p for p in path_or_paths if os.path.isfile(p)]

    records = []
    for filepath in files_to_read:
        with open(filepath, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                line_str = line.strip()
                if not line_str:
                    continue
                try:
                    record = json.loads(line_str)
                    if isinstance(record, dict):
                        records.append(record)
                except Exception:
                    continue

    if not records:
        return pd.DataFrame(columns=[
            "event_id", "timestamp", "student_id", "session_id", "event_type", "source", "data"
        ])

    df = pd.DataFrame(records)
    return df
