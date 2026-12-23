"""Runs the reviewer on the test cases and saves the results. This uses Claude.

    python3 -m evals.run --runs 1             one run of every case
    python3 -m evals.run --runs 1 --only a,b  one run of two cases
    python3 -m evals.run --auto               what the gate needs: missing runs, and a second if needed

Reviews that are already saved for this version of the reviewer are not run again.
"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor

from evals import gate, grade, usage
from evals.cases import load_all
from evals.results import current, load_rows, save_rows
from reviewer.claude import ClaudeError
from reviewer.review import fingerprint, review

AT_ONCE = 4


def run_case(case, number, grader, review=review, judge=grade.judge):
    result, review_cost = review(case.pull)
    graded, judge_cost = grade.grade(case, result["comments"], judge)
    return {"case": case.name, "case_version": case.fingerprint, "grader": grader, "run": number,
            **graded, "cost": round(review_cost + judge_cost, 4), **result}


def missing(rows, cases, runs):
    done = {(row["case"], row["run"]) for row in rows}
    return [(case, n) for n in range(1, runs + 1) for case in cases if (case.name, n) not in done]


def run(cases, runs, reviewer, run_case=run_case):
    """Returns the new rows and the errors. An error is never counted as a missed problem."""
    grader = grade.fingerprint()
    saved = load_rows(reviewer)
    # Rows for cases outside `cases` are kept in the file.
    kept = current(saved, load_all(), grader)
    todo = missing(kept, cases, runs)
    errors = []

    def attempt(job):
        case, number = job
        try:
            return run_case(case, number, grader)
        except ClaudeError as error:
            errors.append(f"{case.name}, run {number}: {error}")

    with ThreadPoolExecutor(AT_ONCE) as pool:
        new = [row for row in pool.map(attempt, todo) if row]
    if new:
        save_rows(reviewer, kept + new)
    for row in new:
        outcome = {k: row[k] for k in ("caught", "false_alarm") if k in row}
        print(f"{row['case']}, run {row['run']}: {json.dumps(outcome)}, ${row['cost']:.3f}")
    return new, errors


def run_and_record(cases, runs, reviewer):
    before = usage.read_limits()
    new, errors = run(cases, runs, reviewer)
    if new:
        cost = sum(row["cost"] for row in new)
        print(usage.record(reviewer, len(new), cost, before, usage.read_limits()))
    if errors:
        sys.exit("These did not finish. Run this again to retry only them:\n" + "\n".join(errors))


def main():
    parser = argparse.ArgumentParser()
    how = parser.add_mutually_exclusive_group(required=True)
    how.add_argument("--runs", type=int)
    how.add_argument("--auto", action="store_true")
    parser.add_argument("--only", help="case names, separated by commas")
    options = parser.parse_args()

    cases = load_all()
    if options.only:
        names = options.only.split(",")
        cases = [case for case in cases if case.name in names]
        if len(cases) != len(names):
            sys.exit("--only names a case that does not exist")

    reviewer = fingerprint()
    if options.runs:
        run_and_record(cases, options.runs, reviewer)
        return
    if not gate.BASELINE.exists():
        run_and_record(cases, 1, reviewer)
        return
    baseline = json.loads(gate.BASELINE.read_text())["reviewer"]
    if reviewer == baseline:
        run_and_record(cases, gate.BASELINE_RUNS, reviewer)
        return
    old = current(load_rows(baseline), cases, grade.fingerprint())
    if gate.summarize(old, cases)["runs"] < gate.BASELINE_RUNS:
        sys.exit("The baseline is missing runs, so there is nothing to compare with. "
                 "Put this version in baseline.json to make it the new baseline.")
    for runs in range(1, gate.MAX_RUNS + 1):
        run_and_record(cases, runs, reviewer)
        if gate.check()[0] != gate.NEEDS_RUN:
            return


if __name__ == "__main__":
    main()
