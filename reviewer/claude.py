"""Asks Claude a question with Claude Code. Claude gets text, returns text, and has no tools."""
import json
import os
import subprocess
import tempfile


class ClaudeError(Exception):
    pass


def ask(model, system_prompt, text, timeout=300):
    """Returns (answer, cost). The cost is at API prices, whatever plan pays for the call."""
    command = ["claude", "-p", "--model", model, "--max-turns", "1", "--output-format", "json",
               "--system-prompt", system_prompt, "--tools", "", "--strict-mcp-config",
               "--setting-sources", "", "--disable-slash-commands", "--no-session-persistence"]
    with tempfile.TemporaryDirectory() as empty:
        try:
            run = subprocess.run(command, input=text, capture_output=True, text=True, cwd=empty,
                                 timeout=timeout, env={**os.environ, "CLAUDE_CODE_DISABLE_ATTACHMENTS": "1"})
        except subprocess.TimeoutExpired:
            raise ClaudeError(f"no answer after {timeout} seconds")
    try:
        answer = json.loads(run.stdout)
    except ValueError:
        answer = {}
    if run.returncode or answer.get("is_error") or not isinstance(answer.get("result"), str):
        raise ClaudeError(answer.get("result") or run.stderr.strip()[-300:] or "Claude Code failed")
    return answer["result"], answer.get("total_cost_usd", 0)


def read_json(answer):
    """Claude sometimes adds a code fence, even when it is told not to."""
    lines = [line for line in answer.splitlines() if not line.startswith("```")]
    try:
        return json.loads("\n".join(lines))
    except ValueError:
        raise ClaudeError("the answer is not JSON")
