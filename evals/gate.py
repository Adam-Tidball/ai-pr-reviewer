"""Fails a pull request that makes the reviewer clearly worse. Reads saved results, so it uses no tokens.

The baseline is the version named in baseline.json, with three runs of every case. A new version
gets one run. If that looks worse, it gets a second, and the average of both decides.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

from evals import grade
from evals.cases import load_all
from evals.results import current, load_rows
from reviewer.review import fingerprint

BASELINE = Path(__file__).parent / "baseline.json"
BASELINE_RUNS = 3
MAX_RUNS = 2
CAUGHT_DROP = 0.10
# With 4 clean cases, one more false alarm is 25 points and can be chance, so it takes two.
FALSE_ALARM_RISE = 0.40

PASS, FAIL, NEEDS_RUN = "pass", "fail", "needs run"


def summarize(rows, cases):
    """Averages over cases, so a case with more runs does not count for more."""
    by_case = defaultdict(list)
    for row in rows:
        by_case[row["case"]].append(row)
    caught = [mean([r["caught"] for r in by_case[c.name]]) for c in cases if not c.clean and by_case[c.name]]
    alarms = [mean([r["false_alarm"] for r in by_case[c.name]]) for c in cases if c.clean and by_case[c.name]]
    return {"caught": mean(caught), "false_alarms": mean(alarms),
            "runs": min((len(by_case[c.name]) for c in cases), default=0)}


def mean(values):
    return sum(values) / len(values) if values else 0


def decide(new, baseline):
    """Compares two summaries. Returns (verdict, reason)."""
    if baseline["runs"] < BASELINE_RUNS:
        return NEEDS_RUN, f"the baseline needs {BASELINE_RUNS} runs of every case and has {baseline['runs']}"
    if new["runs"] < 1:
        return NEEDS_RUN, "this version of the reviewer has not run on every case"
    scores = (f"problems caught {baseline['caught']:.0%} -> {new['caught']:.0%}, "
              f"false alarms {baseline['false_alarms']:.0%} -> {new['false_alarms']:.0%}")
    # The margin keeps rounding from deciding a result that is exactly on the limit.
    worse = (baseline["caught"] - new["caught"] >= CAUGHT_DROP - 1e-9
             or new["false_alarms"] - baseline["false_alarms"] >= FALSE_ALARM_RISE - 1e-9)
    if not worse:
        return PASS, scores
    if new["runs"] < MAX_RUNS:
        return NEEDS_RUN, f"{scores}. That looks worse, so it needs a second run"
    return FAIL, scores


def check():
    reviewer, cases, grader = fingerprint(), load_all(), grade.fingerprint()
    if not BASELINE.exists():
        return PASS, "there is no baseline yet, so nothing is being checked"
    unapproved = [case.name for case in cases if not case.approved]
    if unapproved:
        return FAIL, f"a person has to approve these cases first: {', '.join(unapproved)}"
    baseline = json.loads(BASELINE.read_text())["reviewer"]
    old = summarize(current(load_rows(baseline), cases, grader), cases)
    if reviewer == baseline and old["runs"] >= BASELINE_RUNS:
        return PASS, "the reviewer is the baseline version"
    return decide(summarize(current(load_rows(reviewer), cases, grader), cases), old)


def main():
    verdict, reason = check()
    hint = " Add the `eval` label to run it." if verdict == NEEDS_RUN else ""
    print(f"{'::notice::' if verdict == PASS else '::error::'}Gate: {verdict}. {reason}.{hint}")
    sys.exit(verdict != PASS)


if __name__ == "__main__":
    main()
