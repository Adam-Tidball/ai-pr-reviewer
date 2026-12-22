"""Grades one review of one case."""
import hashlib
import json
from pathlib import Path

from reviewer.claude import ClaudeError, ask, read_json

HERE = Path(__file__).parent
JUDGE_MODEL = "claude-haiku-5-5"
# A reviewer often points at the line above or below the problem.
NEARBY = 5


def fingerprint():
    return hashlib.sha256(b"".join((HERE / name).read_bytes() for name in ("grade.py", "judge.md"))).hexdigest()[:12]


def near(comment, place):
    first, last = place["lines"]
    return comment["path"] == place["path"] and first - NEARBY <= comment["line"] <= last + NEARBY


def judge(problem, comments):
    """Returns whether any comment describes the problem, and what asking cost."""
    question = json.dumps({"known_problem": problem["what"],
                           "comments": {n: c["body"] for n, c in enumerate(comments, 1)}})
    reply = ask(JUDGE_MODEL, (HERE / "judge.md").read_text(), question)
    result = read_json(reply.text)
    matches = result.get("matches") if isinstance(result, dict) else None
    if not isinstance(matches, list) or any(m not in range(1, len(comments) + 1) for m in matches):
        raise ClaudeError("the judge did not answer in the expected format")
    return bool(matches), reply.cost


def grade(case, comments, judge=judge):
    """Returns ({"caught": bool} or {"false_alarm": bool}, cost)."""
    if case.clean:
        unfair = [c for c in comments if not any(near(c, place) for place in case.fair)]
        return {"false_alarm": bool(unfair)}, 0
    candidates = [c for c in comments if near(c, case.problem)]
    if not candidates:
        return {"caught": False}, 0
    caught, cost = judge(case.problem, candidates)
    return {"caught": caught}, cost
