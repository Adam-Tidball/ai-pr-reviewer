"""Saved results: one file for each version of the reviewer, one row for each graded review."""
import json
from pathlib import Path

RESULTS = Path(__file__).parent / "results"


def path_for(reviewer, root=RESULTS):
    return root / f"{reviewer}.json"


def load_rows(reviewer, root=RESULTS):
    path = path_for(reviewer, root)
    return json.loads(path.read_text()) if path.exists() else []


def save_rows(reviewer, rows, root=RESULTS):
    root.mkdir(exist_ok=True)
    rows = sorted(rows, key=lambda row: (row["case"], row["run"]))
    path_for(reviewer, root).write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")


def current(rows, cases, grader):
    """Leaves out rows from an older version of a case or of the grader."""
    wanted = {case.name: case.fingerprint for case in cases}
    return [row for row in rows if row["grader"] == grader and wanted.get(row["case"]) == row["case_version"]]
