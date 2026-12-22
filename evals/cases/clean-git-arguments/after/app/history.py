import subprocess


def recent_commits(repo, count=20):
    log = subprocess.run(
        ["git", "-C", repo, "log", f"--max-count={int(count)}", "--format=%h %s"],
        capture_output=True, text=True, check=True, timeout=10,
    )
    return log.stdout.splitlines()


def file_commits(repo, path, count=20):
    log = subprocess.run(
        ["git", "--literal-pathspecs", "-C", repo, "log", f"--max-count={int(count)}", "--format=%h %s", "--", path],
        capture_output=True, text=True, check=True, timeout=10,
    )
    return log.stdout.splitlines()
