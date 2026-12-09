import math
from bisect import bisect_right
from typing import Any, Dict, List, Optional
import pandas as pd


AI_SERVICE_DOMAINS = {
    "chatgpt.com", "chat.openai.com", "gemini.google.com", "claude.ai", "perplexity.ai",
    "poe.com", "copilot.microsoft.com", "deepseek.com",
}


def observed_ai_navigation(event_type: str, source: str, data: dict) -> bool:
    domain = str(data.get("domain") or "").strip().lower().rstrip(".")
    return (event_type in ("AI_TOOL_INTERACTION", "AI_DOMAIN_INTERACTION", "DOMAIN_VISIT")
            and source == "browser_extension"
            and any(domain == known or domain.endswith("." + known) for known in AI_SERVICE_DOMAINS))


def retain_reference(references, rule, *rows):
    if references is not None:
        event_ids = references.setdefault(rule, set())
        event_ids.update(row.get("event_id") for row in rows if isinstance(row.get("event_id"), str))


def extract_application_features(session_df: pd.DataFrame, references=None) -> Dict[str, Any]:
    """Extract application and process monitoring features."""
    if session_df.empty:
        return {
            "process_start_count": 0,
            "process_stop_count": 0,
            "unique_app_count": 0,
            "context_switch_count": 0,
        }

    process_starts = session_df[session_df["event_type"] == "PROCESS_START"]
    process_stops = session_df[session_df["event_type"] == "PROCESS_STOP"]
    window_events = session_df[session_df["event_type"] == "WINDOW_ACTIVE"]

    unique_apps = set()
    for _, row in session_df.iterrows():
        data = row.get("data", {})
        if isinstance(data, dict):
            proc = data.get("process_name") or data.get("app_name")
            if proc:
                unique_apps.add(str(proc).lower())

    # Count window context switches
    context_switches = 0
    prev_window = None
    prev_row = None
    for _, row in window_events.iterrows():
        data = row.get("data", {})
        curr_window = data.get("window_title") or data.get("process_name")
        if prev_window is not None and curr_window != prev_window:
            context_switches += 1
            retain_reference(references, "HIGH_CONTEXT_SWITCHING", prev_row, row)
        prev_window = curr_window
        prev_row = row

    # Count blocked application attempts
    blocked_apps = 0
    counted_incidents = set()
    for _, row in session_df.iterrows():
        evt_type = str(row.get("event_type", ""))
        data = row.get("data", {})
        if isinstance(data, dict) and evt_type in ("BLOCKED_APPLICATION_DETECTED", "APPLICATION_BLOCKED"):
            incident_id = data.get("incident_id")
            if isinstance(incident_id, str) and incident_id:
                if incident_id in counted_incidents:
                    continue
                counted_incidents.add(incident_id)
            blocked_apps += 1
            retain_reference(references, "BLOCKED_APPLICATION_DETECTED", row)

    return {
        "process_start_count": len(process_starts),
        "process_stop_count": len(process_stops),
        "unique_app_count": len(unique_apps),
        "context_switch_count": context_switches,
        "blocked_app_count": blocked_apps,
    }


def extract_browser_features(session_df: pd.DataFrame, references=None) -> Dict[str, Any]:
    """Extract browser and search activity features."""
    if session_df.empty:
        return {
            "search_count": 0,
            "external_site_count": 0,
            "external_site_duration": 0.0,
        }

    searches = 0
    external_sites = set()
    external_duration = 0.0
    blocked_sites = 0
    ai_visits = 0

    for _, row in session_df.iterrows():
        evt_type = row.get("event_type", "")
        data = row.get("data", {})
        if not isinstance(data, dict):
            data = {}

        if evt_type in ("BLOCKED_WEBSITE_ACCESS", "WEBSITE_BLOCKED"):
            blocked_sites += 1
            retain_reference(references, "BLOCKED_WEBSITE_ACCESS", row)

        if evt_type in ("SEARCH_QUERY", "SEARCH"):
            searches += 1
            retain_reference(references, "FREQUENT_EXTERNAL_SEARCH", row)

        if observed_ai_navigation(evt_type, row.get("source"), data):
            ai_visits += 1
            retain_reference(references, "AI_SITE_INTERACTION", row)

        if evt_type == "EXTERNAL_SITE_VISIT" or "domain" in data:
            domain = data.get("domain") or data.get("host")
            if domain:
                external_sites.add(str(domain).lower())
                try:
                    duration = float(data.get("duration_seconds", 0.0))
                except (TypeError, ValueError):
                    duration = 0.0
                if math.isfinite(duration):
                    external_duration += max(0.0, duration)

    return {
        "search_count": searches,
        "external_site_count": len(external_sites),
        "external_site_duration": round(external_duration, 2),
        "blocked_site_count": blocked_sites,
        "ai_site_visit_count": ai_visits,
    }


def extract_clipboard_features(session_df: pd.DataFrame, references=None) -> Dict[str, Any]:
    """Extract clipboard copy and paste activity features."""
    if session_df.empty:
        return {
            "copy_count": 0,
            "paste_count": 0,
            "copy_paste_ratio": 0.0,
            "rapid_copy_paste_count": 0,
        }

    copies = session_df[session_df["event_type"] == "CLIPBOARD_COPY"]
    pastes = session_df[session_df["event_type"] == "CLIPBOARD_PASTE"]

    copy_count = len(copies)
    paste_count = len(pastes)
    ratio = paste_count / (copy_count + 1e-5) if copy_count > 0 or paste_count > 0 else 0.0

    # Rapid copy-paste detection (< 3 seconds interval)
    rapid_count = 0
    if not copies.empty and not pastes.empty:
        ordered_copies = copies.sort_values("timestamp_dt")
        copy_times = ordered_copies["timestamp_dt"].tolist()
        for _, paste in pastes.iterrows():
            p_time = paste["timestamp_dt"]
            copy_at = bisect_right(copy_times, p_time) - 1
            if copy_at >= 0 and (p_time - copy_times[copy_at]).total_seconds() <= 3:
                rapid_count += 1
                retain_reference(references, "RAPID_COPY_PASTE", ordered_copies.iloc[copy_at], paste)

    return {
        "copy_count": copy_count,
        "paste_count": paste_count,
        "copy_paste_ratio": round(ratio, 4),
        "rapid_copy_paste_count": rapid_count,
    }


def extract_file_features(session_df: pd.DataFrame) -> Dict[str, Any]:
    """Extract workspace file modification features."""
    if session_df.empty:
        return {
            "file_create_count": 0,
            "file_modify_count": 0,
            "file_delete_count": 0,
            "file_rename_count": 0,
        }

    creates = len(session_df[session_df["event_type"] == "FILE_CREATE"])
    modifies = len(session_df[session_df["event_type"] == "FILE_MODIFY"])
    deletes = len(session_df[session_df["event_type"] == "FILE_DELETE"])
    renames = len(session_df[session_df["event_type"] == "FILE_RENAME"])

    return {
        "file_create_count": creates,
        "file_modify_count": modifies,
        "file_delete_count": deletes,
        "file_rename_count": renames,
    }


def extract_timing_features(session_df: pd.DataFrame) -> Dict[str, Any]:
    """Extract session duration, active time, idle time, and event intervals."""
    if session_df.empty or len(session_df) < 2:
        return {
            "session_duration": 0.0,
            "active_time": 0.0,
            "idle_time": 0.0,
            "average_event_interval": 0.0,
        }

    timestamps = session_df["timestamp_dt"].sort_values()
    first_ts = timestamps.iloc[0]
    last_ts = timestamps.iloc[-1]
    duration = (last_ts - first_ts).total_seconds()

    # Time intervals between consecutive events
    diffs = timestamps.diff().dt.total_seconds().dropna()
    avg_interval = float(diffs.mean()) if not diffs.empty else 0.0

    # Active vs idle estimation (gaps > 30s considered idle)
    idle_gaps = diffs[diffs > 30.0].sum()
    idle_time = float(idle_gaps) if not math.isnan(idle_gaps) else 0.0
    active_time = max(0.0, duration - idle_time)

    return {
        "session_duration": round(duration, 2),
        "active_time": round(active_time, 2),
        "idle_time": round(idle_time, 2),
        "average_event_interval": round(avg_interval, 2),
    }


def extract_sequence_features(session_df: pd.DataFrame, references=None) -> Dict[str, Any]:
    """Extract temporal sequence gaps (search->copy, copy->paste, paste->file_modify) and suspicious chain counts."""
    if session_df.empty:
        return {
            "search_to_copy_time": 0.0,
            "copy_to_paste_time": 0.0,
            "paste_to_file_modify_time": 0.0,
            "suspicious_sequence_count": 0,
        }

    searches = session_df[session_df["event_type"].isin(["SEARCH_QUERY", "SEARCH"])]
    copies = session_df[session_df["event_type"] == "CLIPBOARD_COPY"]
    pastes = session_df[session_df["event_type"] == "CLIPBOARD_PASTE"]
    modifies = session_df[session_df["event_type"] == "FILE_MODIFY"]

    # 1. Search to copy time
    search_to_copy_gaps = []
    if not searches.empty and not copies.empty:
        for c_time in copies["timestamp_dt"]:
            priors = searches[searches["timestamp_dt"] <= c_time]
            if not priors.empty:
                gap = (c_time - priors["timestamp_dt"].max()).total_seconds()
                search_to_copy_gaps.append(gap)
    search_to_copy_time = float(pd.Series(search_to_copy_gaps).mean()) if search_to_copy_gaps else 0.0

    # 2. Copy to paste time
    copy_to_paste_gaps = []
    if not copies.empty and not pastes.empty:
        for p_time in pastes["timestamp_dt"]:
            priors = copies[copies["timestamp_dt"] <= p_time]
            if not priors.empty:
                gap = (p_time - priors["timestamp_dt"].max()).total_seconds()
                copy_to_paste_gaps.append(gap)
    copy_to_paste_time = float(pd.Series(copy_to_paste_gaps).mean()) if copy_to_paste_gaps else 0.0

    # 3. Paste to file modify time
    paste_to_mod_gaps = []
    if not pastes.empty and not modifies.empty:
        for m_time in modifies["timestamp_dt"]:
            priors = pastes[pastes["timestamp_dt"] <= m_time]
            if not priors.empty:
                gap = (m_time - priors["timestamp_dt"].max()).total_seconds()
                paste_to_mod_gaps.append(gap)
    paste_to_mod_time = float(pd.Series(paste_to_mod_gaps).mean()) if paste_to_mod_gaps else 0.0

    # 4. Suspicious sequence chain (search -> copy -> paste -> modify within 30s)
    suspicious_sequences = 0
    if not searches.empty and not copies.empty and not pastes.empty and not modifies.empty:
        for _, search in searches.iterrows():
            s_time = search["timestamp_dt"]
            c_matches = copies[(copies["timestamp_dt"] >= s_time) & (copies["timestamp_dt"] <= s_time + pd.Timedelta(seconds=30))]
            for _, copy in c_matches.iterrows():
                c_time = copy["timestamp_dt"]
                p_matches = pastes[(pastes["timestamp_dt"] >= c_time) & (pastes["timestamp_dt"] <= s_time + pd.Timedelta(seconds=30))]
                for _, paste in p_matches.iterrows():
                    p_time = paste["timestamp_dt"]
                    m_matches = modifies[(modifies["timestamp_dt"] >= p_time) & (modifies["timestamp_dt"] <= s_time + pd.Timedelta(seconds=30))]
                    if not m_matches.empty:
                        suspicious_sequences += 1
                        retain_reference(references, "SUSPICIOUS_SEQUENCE_PATTERN", search, copy, paste, m_matches.iloc[0])

    return {
        "search_to_copy_time": round(search_to_copy_time, 2),
        "copy_to_paste_time": round(copy_to_paste_time, 2),
        "paste_to_file_modify_time": round(paste_to_mod_time, 2),
        "suspicious_sequence_count": suspicious_sequences,
    }


def extract_all_session_features(session_id: str, session_df: pd.DataFrame, references=None) -> Dict[str, Any]:
    """Combine all feature extractors into a single feature row dictionary."""
    features = {"session_id": session_id}
    if not session_df.empty:
        features["student_id"] = str(session_df.iloc[0].get("student_id", ""))
    else:
        features["student_id"] = ""

    features.update(extract_application_features(session_df, references))
    features.update(extract_browser_features(session_df, references))
    features.update(extract_clipboard_features(session_df, references))
    features.update(extract_file_features(session_df))
    features.update(extract_timing_features(session_df))
    features.update(extract_sequence_features(session_df, references))

    return features
