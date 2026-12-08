"""Shared helpers for the harness plugin. Standard library only."""
import datetime
import json
import os
import signal
import subprocess
import sys
from pathlib import Path


def cave_dir():
    return Path(os.environ.get("HARNESS_CAVE_DIR", Path.home() / "Coding" / "cave")).expanduser()


def data_dir():
    base = os.environ.get("CLAUDE_PLUGIN_DATA") or Path.home() / ".local" / "state" / "harness"
    path = Path(base)
    path.mkdir(parents=True, exist_ok=True)
    return path


def state_dir():
    """Fixed folder shared with the statusline tap, which runs outside the plugin and has no CLAUDE_PLUGIN_DATA."""
    path = Path(os.environ.get("HARNESS_STATE") or Path.home() / ".local" / "state" / "harness")
    path.mkdir(parents=True, exist_ok=True)
    return path


def cursor():
    """Cursor hooks pass --cursor. Claude Code and Codex share one hook format."""
    return "--cursor" in sys.argv


class HookDeadline(BaseException):
    """Escape even optional integrations that recover from ordinary exceptions."""


def run_hook(main, *, guard=False):
    """CLI only. Bound the whole hook on Linux, macOS and WSL, including slow IO."""
    def expired(*_):
        raise HookDeadline()

    signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, 0.75)
    try:
        return main()
    except HookDeadline:
        if guard:
            print(json.dumps(deny("Guard timed out. Check the working tree before retrying.")))
        else:
            print("Harness hook timed out. Coverage unknown.", file=sys.stderr)
    except Exception:
        print("Harness hook unavailable. Check input and repo state.", file=sys.stderr)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    return 0


def read_hook_input():
    """The hook payload in Claude Code's shape, whichever agent sent it."""
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        return {}
    if not isinstance(payload, dict):
        return {}
    if cursor():
        roots = payload.get("workspace_roots") or []
        payload.setdefault("cwd", roots[0] if roots and isinstance(roots, list) else ".")
        if "command" in payload:
            payload = {**payload, "tool_name": "Bash", "tool_input": {"command": payload["command"]}}
    if not isinstance(payload.get("cwd", "."), str) or "\0" in payload.get("cwd", ""):
        return {}
    if not isinstance(payload.get("tool_input"), dict):
        payload["tool_input"] = {}
    return payload


def deny(reason):
    if cursor():
        return {"permission": "deny", "user_message": reason, "agent_message": reason}
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def session_context(text):
    if cursor():
        return {"additional_context": text}
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}


def git(cwd, *args, timeout=5):
    try:
        out = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def repo_root(cwd):
    top = git(cwd, "rev-parse", "--show-toplevel")
    return Path(top) if top else None


def dirty_count(cwd, *, timeout=5):
    status = git(cwd, "status", "--porcelain", timeout=timeout)
    return None if status is None else len([line for line in status.splitlines() if line.strip()])


def log_event(kind, **fields):
    """Append one usage event. Measuring what fires is how dead rules get found and removed."""
    record = {"ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "kind": kind, **fields}
    try:
        with open(data_dir() / "events.jsonl", "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")
    except OSError:
        pass


def read_events():
    path = data_dir() / "events.jsonl"
    if not path.exists():
        return []
    events = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            continue
    return events


def cave_project(root):
    """Return the Cave registry entry whose path resolves to this repository, if any."""
    registry = cave_dir() / "registry" / "projects.json"
    if root is None or not registry.exists():
        return None
    try:
        projects = json.loads(registry.read_text(encoding="utf-8"))["projects"]
    except (ValueError, KeyError, OSError, TypeError):
        return None
    target = Path(root).resolve()
    for project in projects if isinstance(projects, list) else []:
        if not isinstance(project, dict) or not isinstance(project.get("path"), str):
            continue
        if (registry.parent.parent / project["path"]).resolve() == target:
            return project
    return None
