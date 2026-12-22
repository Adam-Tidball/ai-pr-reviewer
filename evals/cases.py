"""Loads the test cases. CASES.md describes the format."""
import difflib
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

CASES = Path(__file__).parent / "cases"


@dataclass(frozen=True)
class Case:
    name: str
    pull: dict
    problem: dict | None
    fair: list
    approved: bool
    fingerprint: str

    @property
    def clean(self):
        return self.problem is None


def read_tree(root):
    return {str(p.relative_to(root)): p.read_text() for p in sorted(root.rglob("*")) if p.is_file()}


def changed_file(path, before, after):
    status = "added" if before is None else "removed" if after is None else "modified"
    diff = list(difflib.unified_diff((before or "").splitlines(), (after or "").splitlines(), lineterm=""))
    return {"path": path, "status": status, "patch": "\n".join(diff[2:]),
            "content": after if status == "modified" else None}


def load(folder):
    about = json.loads((folder / "case.json").read_text())
    before, after = read_tree(folder / "before"), read_tree(folder / "after")
    files = [changed_file(path, before.get(path), after.get(path))
             for path in sorted(before | after) if before.get(path) != after.get(path)]
    pull = {"guide": about.get("guide"), "title": about["title"], "body": about["body"],
            "discussion": about.get("discussion", []), "files": files}
    problem, fair = about["problem"], about.get("fair", [])
    for place in fair + ([problem] if problem else []):
        first, last = place["lines"]
        if not 1 <= first <= last <= len(after[place["path"]].splitlines()):
            raise ValueError(f"{folder.name}: lines {first} to {last} are not in {place['path']}")
    # Approval is left out, so approving a label does not throw away results.
    content = json.dumps([pull, problem, fair], sort_keys=True)
    return Case(folder.name, pull, problem, fair, about["approved"],
                hashlib.sha256(content.encode()).hexdigest()[:12])


def load_all(root=CASES):
    return [load(folder) for folder in sorted(root.iterdir()) if folder.is_dir()]
