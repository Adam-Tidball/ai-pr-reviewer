"""Reviews one pull request. The evals and the live reviewer both call review()."""
import hashlib
import json
import os
import sys
from pathlib import Path

from reviewer.claude import ClaudeError, ask, read_json
from reviewer.render import render

HERE = Path(__file__).parent
MAX_COMMENTS = 5


def config():
    return json.loads((HERE / "config.json").read_text())


def fingerprint():
    """Changes whenever anything that can change a review does."""
    digest = hashlib.sha256()
    for name in ("claude.py", "config.json", "prompt.md", "render.py", "review.py"):
        digest.update((HERE / name).read_bytes())
    return digest.hexdigest()[:12]


def parse(answer):
    review = read_json(answer)
    if not isinstance(review, dict) or not isinstance(review.get("summary"), str):
        raise ClaudeError("the review has no summary")
    comments = review.get("comments", [])
    if not isinstance(comments, list):
        raise ClaudeError("the review's comments are not a list")
    valid = [{"path": c["path"], "line": c["line"], "body": c["body"]} for c in comments
             if isinstance(c, dict) and isinstance(c.get("path"), str)
             and type(c.get("line")) is int and isinstance(c.get("body"), str)]
    return {"summary": review["summary"], "comments": valid[:MAX_COMMENTS]}


def review(pull):
    reply = ask(config()["model"], (HERE / "prompt.md").read_text(), render(pull))
    return parse(reply.text), reply.cost


def main():
    if not os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
        print("::warning::No review ran. Add the CLAUDE_CODE_OAUTH_TOKEN secret to turn reviews on.")
        return
    try:
        result, cost = review(json.loads(Path(sys.argv[1]).read_text()))
    except ClaudeError as error:
        sys.exit(f"::error::{error}")
    print(f"{len(result['comments'])} comments, about ${cost:.2f} at API prices")
    # GitHub drops a job output that contains a secret, so this is also a last check.
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        output.write(f"review={json.dumps(result)}\n")


if __name__ == "__main__":
    main()
