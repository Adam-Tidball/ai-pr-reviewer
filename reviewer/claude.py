"""Asks Claude a question with Claude Code. Claude gets text, returns text, and has no tools."""
import json
import os
import subprocess
import tempfile
from dataclasses import dataclass


class ClaudeError(Exception):
    pass


@dataclass(frozen=True)
class Reply:
    text: str
    # At API prices, whatever plan pays for the call.
    cost: float
    # How full each plan limit is after the call, as {"five_hour": {"utilization": 0.09, "resetsAt": ...}}.
    # Empty when Claude Code does not report it, for example with an API key.
    limits: dict


def ask(model, system_prompt, text, timeout=300):
    command = ["claude", "-p", "--model", model, "--max-turns", "1", "--output-format", "stream-json", "--verbose",
               "--system-prompt", system_prompt, "--tools", "", "--strict-mcp-config",
               "--setting-sources", "", "--disable-slash-commands", "--no-session-persistence"]
    with tempfile.TemporaryDirectory() as empty:
        try:
            run = subprocess.run(command, input=text, capture_output=True, text=True, cwd=empty,
                                 timeout=timeout, env={**os.environ, "CLAUDE_CODE_DISABLE_ATTACHMENTS": "1"})
        except subprocess.TimeoutExpired:
            raise ClaudeError(f"no answer after {timeout} seconds")
    return read_events(run.stdout, run.returncode, run.stderr)


def read_events(output, exit_code=0, errors=""):
    answer, limits = {}, {}
    for line in output.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "result":
            answer = event
        elif event.get("type") == "rate_limit_event":
            limits = event.get("rate_limit_info", {}).get("unifiedWindows") or limits
    if exit_code or answer.get("is_error") or not isinstance(answer.get("result"), str):
        raise ClaudeError(answer.get("result") or errors.strip()[-300:] or "Claude Code failed")
    return Reply(answer["result"], answer.get("total_cost_usd", 0), limits)


def read_json(answer):
    """Claude sometimes adds a code fence, even when it is told not to."""
    lines = [line for line in answer.splitlines() if not line.startswith("```")]
    try:
        return json.loads("\n".join(lines))
    except ValueError:
        raise ClaudeError("the answer is not JSON")
