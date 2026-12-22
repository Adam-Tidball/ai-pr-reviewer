"""Reads a pull request from GitHub, and posts a review to it. Both use the gh command."""
import base64
import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote


def gh(*args, body=None):
    command = ["gh", "api", *args] + (["--input", "-"] if body else [])
    run = subprocess.run(command, input=json.dumps(body) if body else None,
                         capture_output=True, text=True)
    if run.returncode:
        raise RuntimeError(f"gh api {args[0]}: {run.stderr.strip()}")
    return json.loads(run.stdout)


def pages(path):
    items, page = [], 1
    while batch := gh(f"{path}?per_page=100&page={page}"):
        items += batch
        page += 1
    return items


def file_text(repo, path, ref=None):
    query = f"?ref={ref}" if ref else ""
    try:
        file = gh(f"repos/{repo}/contents/{quote(path)}{query}")
    except RuntimeError:
        return None
    return base64.b64decode(file.get("content", "")).decode("utf-8", "ignore")


def read_pull(repo, number):
    pull = gh(f"repos/{repo}/pulls/{number}")
    discussion = [f"[{c['user']['login']}] {c['body']}" for c in pages(f"repos/{repo}/issues/{number}/comments")]
    discussion += [f"[{r['user']['login']}] {r['body']}" for r in pages(f"repos/{repo}/pulls/{number}/reviews") if r["body"]]
    discussion += [f"[{c['user']['login']} on {c['path']}:{c['line']}] {c['body']}"
                   for c in pages(f"repos/{repo}/pulls/{number}/comments")]
    files = []
    for file in pages(f"repos/{repo}/pulls/{number}/files"):
        # A file without a patch is an image or too large.
        whole = "patch" in file and file["status"] not in ("added", "removed")
        files.append({"path": file["filename"], "status": file["status"], "patch": file.get("patch"),
                      "content": file_text(repo, file["filename"], pull["head"]["sha"]) if whole else None})
    # REVIEW.md comes from the default branch, so a pull request cannot change its own review.
    return {"guide": file_text(repo, "REVIEW.md"), "title": pull["title"], "body": pull["body"],
            "discussion": discussion, "files": files}


def post_review(repo, number, head, review):
    body = review["summary"]
    for comment in review["comments"]:
        try:
            gh(f"repos/{repo}/pulls/{number}/comments", body={**comment, "side": "RIGHT", "commit_id": head})
        except RuntimeError:
            # GitHub refuses a line outside the change, so keep that comment in the summary.
            body += f"\n\n**{comment['path']}:{comment['line']}** {comment['body']}"
    gh(f"repos/{repo}/pulls/{number}/reviews", body={"event": "COMMENT", "commit_id": head, "body": body})


def main():
    repo, number = os.environ["GITHUB_REPOSITORY"], os.environ["PR"]
    if sys.argv[1] == "read":
        Path(sys.argv[2]).write_text(json.dumps(read_pull(repo, number)))
    else:
        post_review(repo, number, os.environ["HEAD_SHA"], json.loads(os.environ["REVIEW"]))


if __name__ == "__main__":
    main()
