#!/usr/bin/env python3
"""PostToolUse(Skill) hook: record which skills actually run, per repo."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import run_hook, log_event, read_hook_input, repo_root  # noqa: E402


def main():
    payload = read_hook_input()
    skill = (payload.get("tool_input") or {}).get("skill")
    if isinstance(skill, str) and skill:
        cwd = payload.get("cwd") or "."
        log_event("skill", root=str(repo_root(cwd) or cwd), skill=skill)
    return 0


if __name__ == "__main__":
    sys.exit(run_hook(main))
