"""Records what each eval run used: its cost at API prices, and how far it moved the plan's limits.

This repo is public, so only the change is saved, not how full the plan is.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from evals.grade import JUDGE_MODEL
from reviewer.claude import ClaudeError, ask

LOG = Path(__file__).parent / "results" / "usage.json"
WINDOWS = {"five_hour": "5-hour limit", "seven_day": "weekly limit"}


def read_limits():
    """Makes a tiny request, because Claude Code only reports the limits with an answer."""
    try:
        return ask(JUDGE_MODEL, "Answer with one word.", "Say ok.").limits
    except ClaudeError:
        return {}


def points_used(before, after):
    """Percentage points used in each window. None if it can't be read, or the window reset in between."""
    used = {}
    for window in WINDOWS:
        old, new = before.get(window, {}), after.get(window, {})
        known = "utilization" in old and "utilization" in new and old.get("resetsAt") == new.get("resetsAt")
        used[window] = round(100 * (new["utilization"] - old["utilization"]), 1) if known else None
    return used


def record(reviewer, reviews, cost, before, after, log=LOG):
    entries = json.loads(log.read_text()) if log.exists() else []
    entry = {"when": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "reviewer": reviewer,
             "reviews": reviews, "cost": round(cost, 2), "points_used": points_used(before, after)}
    log.parent.mkdir(exist_ok=True)
    log.write_text(json.dumps([*entries, entry], indent=1) + "\n")
    parts = [f"{name}: {'unknown' if entry['points_used'][window] is None else entry['points_used'][window]}"
             for window, name in WINDOWS.items()]
    total = sum(e["cost"] for e in [*entries, entry])
    return (f"{reviews} reviews, about ${entry['cost']:.2f} at API prices (${total:.2f} for all runs so far). "
            f"Percentage points of the plan used: {', '.join(parts)}")
