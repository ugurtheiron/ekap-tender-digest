"""Remember tender IDs across runs so each report can flag what's new."""

import json
import os

HISTORY_FILE = os.path.join(os.path.dirname(__file__), "history.json")


def mark_new(tenders, history_file=None):
    """Set is_new on each tender and fold its ID into the history file."""
    path = history_file or HISTORY_FILE
    try:
        with open(path, encoding="utf-8") as f:
            seen = set(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        seen = set()

    for t in tenders:
        t["is_new"] = t["tender_id"] not in seen

    seen.update(t["tender_id"] for t in tenders)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(sorted(seen), f, indent=0)
    return tenders
