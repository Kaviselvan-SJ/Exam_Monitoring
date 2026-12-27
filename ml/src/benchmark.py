"""Build reproducible synthetic sessions using only signals available to online clients."""
import argparse
import random
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.extend(str(ROOT / module / "src") for module in ("data-generator", "data-pipeline"))

from cleaning import clean_events_dataframe
from features import extract_all_session_features
from generator import SyntheticDataGenerator


def online_events(events, rng):
    # Vary the observed portion and drop individual events to simulate gaps.
    length = rng.randint(12, len(events))
    start = rng.randint(0, len(events) - length)
    loss = rng.uniform(0, 0.25)
    # A single incidental visit does not establish assistance.
    if rng.random() < 0.15:
        yield dict(events[start], event_id=events[start]["event_id"] + "-visit",
                   event_type="DOMAIN_VISIT", source="browser_extension", data={"domain": "chatgpt.com"})
    for event in events[start:start + length]:
        kind = event["event_type"]
        if kind == "CLIPBOARD_PASTE" or rng.random() < loss:
            continue
        if kind == "EXTERNAL_SITE_VISIT":
            event = dict(event, event_type="DOMAIN_VISIT", data={"domain": event["data"]["domain"]})
        elif kind == "SEARCH_QUERY":
            event = dict(event, event_type="SEARCH", data={"domain": "google.com"})
        yield event

        # Ordinary searches and copies can also occur during permitted work.
        if rng.random() < 0.08:
            search = rng.choice([True, False])
            yield dict(event, event_id=event["event_id"] + "-extra",
                       event_type="SEARCH" if search else "CLIPBOARD_COPY",
                       source="browser_extension" if search else "clipboard_monitor",
                       data={"domain": "google.com"} if search else {})


def build_dataset(seed, count):
    events, sessions = SyntheticDataGenerator(seed=seed, num_sessions=count).generate_dataset()
    grouped = defaultdict(list)
    for event in events:
        grouped[event["session_id"]].append(event)
    rng = random.Random(seed + 1)
    rows = []
    for session in sessions:
        session_id = session["session_id"]
        observed = list(online_events(grouped[session_id], rng))
        clean = clean_events_dataframe(pd.DataFrame(observed))
        row = extract_all_session_features(session_id, clean)
        row["label"] = session["label"]
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--count", type=int, default=1200)
    parser.add_argument("--output", type=Path, default=Path("build/ml/online.csv"))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    build_dataset(args.seed, args.count).to_csv(args.output, index=False, lineterminator="\n")
