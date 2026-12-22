"""Turns a pull request into the text that Claude reviews."""
import re

SKIPPED = re.compile(r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|uv\.lock)$|\.min\.")
MAX_FILE = 60_000
MAX_TOTAL = 400_000


def number_lines(patch):
    """Number each line as it is in the new file, so that comments land on the right line."""
    numbered, line_number = [], 0
    for line in patch.split("\n"):
        if line.startswith("@@"):
            line_number = int(re.match(r"@@ -\S+ \+(\d+)", line).group(1))
            numbered.append(line)
        elif line.startswith("\\"):
            continue
        elif line.startswith("-"):
            numbered.append("      " + line)
        else:
            numbered.append(f"{line_number:5d} {line}")
            line_number += 1
    return "\n".join(numbered)


def render(pull):
    """`pull` has guide, title, body, discussion (a list of strings) and files.

    Each file has path, status, patch and content. content is None for added and removed files,
    because the patch already holds all of their text.
    """
    files = [f for f in pull["files"] if f["patch"] and not SKIPPED.search(f["path"])]
    parts = ["=== REVIEW.md", pull["guide"] or "(none)", "=== TITLE, DESCRIPTION AND DISCUSSION"]
    parts += [pull["title"], pull["body"] or "", *pull["discussion"]]
    for file in files:
        parts += [f"=== CHANGE TO {file['path']} ({file['status']})", number_lines(file["patch"])]
    for file in files:
        if file["content"] is not None:
            parts += [f"=== WHOLE FILE {file['path']}", file["content"][:MAX_FILE]]
    # Claude Code loads "@path" as a file, even with no tools.
    return "\n".join(parts)[:MAX_TOTAL].replace("@", "＠") + "\n"
