#!/usr/bin/env python3
"""Debrief hooks: facts about each turn, shown to Ian when the turn ends.

One script, routed by hook_event_name:
  UserPromptSubmit         stamp the turn start (git snapshot, transcript offset, limits)
  PostToolUse(+Failure)    log edits and check commands to a per-session ledger
  SubagentStart/Stop       log which subagents ran, how long, and the reviewer's verdict
  Stop                     systemMessage with Files / Check / Risk / Agents / Tree / Queue / Time / Session
  SessionEnd               delete the ledger and the mode
Conversation turns get no facts. /brainstorm, /critique, /diagnose and /learn start a mode whose
footer the UserPromptSubmit hook repeats every turn until Ian ends it.

Tool events are observations. They cannot establish a passing check. The model writes the story part (Done / Why / ELI5 / ...)
because the session card asks it to. Disable with HARNESS_DEBRIEF=0.
"""
import datetime
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import verify_commands  # noqa: E402
from common import run_hook, cursor, data_dir, git, read_hook_input, repo_root, state_dir  # noqa: E402

EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
CHECK = re.compile(r"\b(pytest|unittest|make (verify|check|test|lint|typecheck)|npm (run )?(test|verify|check|lint|typecheck)"
                   r"|pnpm (test|verify|check|lint)|yarn (test|verify|check|lint)|vitest|jest|tsc|ruff|eslint|mypy"
                   r"|cargo (test|check|clippy)|go (test|vet))\b")
RISK = re.compile(r"(^|/)(migrations?|alembic)/|\.sql$|(^|/)\.env|auth|secret|\.pem$|\.key$|(^|/)\.github/workflows/"
                  r"|(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|uv\.lock|Cargo\.lock|Gemfile\.lock)$",
                  re.IGNORECASE)
QUEUE_ITEM = re.compile(r"^- \[([ ~x])\] (.+)$")
VERDICT = re.compile(r"Verdict:\s*(ship|fix first(?:\s*\((\d+)[^)]*\))?)", re.IGNORECASE)
TREE_LINES, TREE_AGE, PING_AFTER, MAX_FILES = 300, 86400, 300, 5

# Opt-in conversation modes. The /<mode> skill starts one; the hook repeats its footer every turn until it ends.
MODES = {
    "brainstorm": ("build it", "Think, don't build. End with Ideas / Best bet / Open questions / Decide / "
                               "Queue it? (ready `/next add \"<task>\" --done \"<check>\"` lines)."),
    "critique": ("fix it", "Read and judge, don't edit. End with Findings (path:line, must/should/nice, problem, fix) / "
                         "Fix first / Not checked."),
    "diagnose": ("fixed", "Reproduce, then one hypothesis at a time. End with Hypothesis / Evidence / Ruled out / Next test."),
    "learn": (None, "Explain from first principles with this repo's code. End with ELI5 / Principle / Try it yourself / Go deeper."),
}
MODE_START = re.compile(r"^/(brainstorm|critique|diagnose|learn|chat)\b")  # not /review, /debug: built-ins


def ledger_path(session_id):
    folder = data_dir() / "ledger"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / (re.sub(r"[^\w-]", "_", session_id) + ".jsonl")


def append(session_id, record):
    try:
        with open(ledger_path(session_id), "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"ts": time.time(), **record}) + "\n")
    except OSError:
        pass


def read_ledger(session_id):
    try:
        lines = ledger_path(session_id).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    rows = []
    for line in lines:
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def dirty(root):
    """{path: mtime_ns or -1 if deleted} for every uncommitted path."""
    try:  # not common.git: its strip() eats the leading space of the first porcelain line
        status = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "-uall", "-z"],
                                capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return {}
    found, entries, skip = {}, status.split("\0")[:4000], False
    for entry in entries:
        if skip or len(entry) < 4:
            skip = False  # the old name that follows a rename or copy entry
            continue
        skip = entry[0] in "RC"
        path = entry[3:]
        try:
            found[path] = (root / path).stat().st_mtime_ns
        except OSError:
            found[path] = -1
    return found


def numstat(root, paths):
    """{path: (added, deleted)} for tracked changes; untracked files count their lines as added."""
    stats = {}
    out = git(root, "diff", "HEAD", "--numstat", "--", *paths) if paths else ""
    for line in (out or "").splitlines():
        parts = line.split("\t")
        if len(parts) == 3:
            stats[parts[2]] = (int(parts[0]) if parts[0].isdigit() else 0, int(parts[1]) if parts[1].isdigit() else 0)
    for path in paths:
        if path not in stats and (root / path).is_file():
            try:
                with open(root / path, "rb") as handle:
                    data = handle.read(1_000_000)
                stats[path] = (data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0), 0)
            except OSError:
                pass
    return stats


def turn_tokens(transcript, offset):
    """Sum usage of assistant entries written since the turn started. One entry per request id."""
    usage = {}
    try:
        with open(transcript, "rb") as handle:
            handle.seek(offset or 0)
            data = handle.read(20_000_000)
    except (OSError, TypeError):
        return None
    for line in data.splitlines():
        if b'"usage"' not in line:
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        message = entry.get("message") if isinstance(entry, dict) else None
        if entry.get("type") != "assistant" or not isinstance(message, dict) or not isinstance(message.get("usage"), dict):
            continue
        u = message["usage"]
        total = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
                    if isinstance(u.get(k), int))
        key = entry.get("requestId") or entry.get("uuid")
        usage[key] = max(usage.get(key, 0), total)
    return sum(usage.values())


def short(n):
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1e3 else str(n)


def duration(seconds):
    seconds = int(seconds)
    return f"{seconds // 3600}h {seconds % 3600 // 60}m" if seconds >= 3600 else f"{seconds // 60}m {seconds % 60:02d}s"


def limits_now(session_id):
    folder = state_dir()
    limits = read_json(folder / "limits.json")
    context = read_json(folder / "context" / (re.sub(r"[^\w-]", "_", session_id) + ".json")).get("used_percentage")
    return limits if isinstance(limits, dict) else {}, context


def time_line(start, now, tokens, limits_start, session_id):
    parts = [duration(now - start["ts"])]
    if tokens:
        parts.append(f"≈{short(tokens)} tokens")
    limits, context = limits_now(session_id)
    for key, label in (("five_hour", "5h"), ("seven_day", "week")):
        window = limits.get(key) or {}
        pct = window.get("used_percentage")
        if not isinstance(pct, (int, float)):
            continue
        before = ((limits_start or {}).get(key) or {}).get("used_percentage")
        text = f"{label} {pct:.0f}%"
        if isinstance(before, (int, float)) and pct >= before:
            text = f"{label} +{pct - before:.0f}% (now {pct:.0f}%)"
        if key == "five_hour" and isinstance(window.get("resets_at"), (int, float)):
            text += f" resets {datetime.datetime.fromtimestamp(window['resets_at']).strftime('%H:%M')}"
        parts.append(text)
    if isinstance(context, (int, float)):
        parts.append(f"context {context:.0f}%")
    return "Time     " + " · ".join(parts)


def files_line(root, touched, stats):
    shown = []
    for path in touched[:MAX_FILES]:
        if not (root / path).exists():
            shown.append(f"{path} (deleted)")
        elif path in stats:
            added, deleted = stats[path]
            shown.append(f"{path} (+{added} −{deleted})")
        else:
            shown.append(path)
    more = len(touched) - MAX_FILES
    return "Files    " + " · ".join(shown) + (f" · +{more} more" if more > 0 else "")


def check_line(root, rows, last_edit):
    checks = [r for r in rows if r.get("k") == "check"]
    if not checks:
        hint = (verify_commands(root) if root else []) or ["a relevant check"]
        return f"Check    unverified · no check event observed. Run {hint[0]}."
    # Old ledgers have ok=True for a mere PostToolUse event. Never promote it.
    failures = sum(r.get("failed") is True or r.get("ok") is False for r in checks)
    detail = f"{len(checks)} possible check event(s)"
    if failures:
        detail += f", {failures} tool failure(s) reported"
    if checks[-1]["ts"] < last_edit:
        detail += ", stale after edit"
    return f"Check    unverified · {detail}. Inspect actual results on final files."



def tree_line(root, current):
    if not current:
        return None
    stats = numstat(root, list(current))
    lines = sum(a + d for a, d in stats.values())
    times = [m for m in current.values() if m > 0]
    age = time.time() - min(times) / 1e9 if times else 0
    if lines < TREE_LINES and age < TREE_AGE:
        return None
    text = f"Tree     {lines} lines uncommitted across {len(current)} files"
    if age >= TREE_AGE:
        text += f" · oldest {int(age // 86400)}d"
    return text + " · commit a checkpoint?"


def queue_line(root):
    path = root / ".harness" / "next.md"
    try:
        items = [QUEUE_ITEM.match(line) for line in path.read_text(encoding="utf-8").splitlines()]
    except OSError:
        return None
    items = [m for m in items if m]
    if not items:
        return None
    done = sum(1 for m in items if m.group(1) == "x")
    now = next((m.group(2).split(" · ")[0] for m in items if m.group(1) == "~"), None)
    return f"Queue    {done}/{len(items)} done" + (f" · now: {now}" if now else "")


def mode_path(session_id):
    folder = data_dir() / "mode"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / re.sub(r"[^\w-]", "_", session_id)


def update_mode(session_id, prompt):
    """Start, keep or end this session's mode from what Ian typed. Returns the active mode or None."""
    path = mode_path(session_id)
    try:
        mode = path.read_text(encoding="utf-8").strip() or None
    except OSError:
        mode = None
    text = prompt.strip().lower()
    started = MODE_START.match(text)
    if started:
        mode = None if started.group(1) == "chat" else started.group(1)
    elif mode and ("normal mode" in text or f"stop {mode}" in text or (MODES[mode][0] and MODES[mode][0] in text)):
        mode = None
    if mode:
        path.write_text(mode, encoding="utf-8")
    else:
        path.unlink(missing_ok=True)
    return mode if mode in MODES else None


def on_prompt(payload, session_id):
    cwd = payload.get("cwd") or "."
    root = repo_root(cwd)
    transcript = payload.get("transcript_path")
    try:
        offset = os.path.getsize(transcript) if transcript else 0
    except OSError:
        offset = 0
    limits, context = limits_now(session_id)
    append(session_id, {"k": "turn", "offset": offset, "limits": limits,
                        "dirty": dirty(root) if root else {}, "head": git(root, "rev-parse", "HEAD") if root else None})
    _prune()
    notes = []
    mode = update_mode(session_id, str(payload.get("prompt") or ""))
    if mode:
        exit_word = f'"{MODES[mode][0]}", ' if MODES[mode][0] else ""
        notes.append(f"{mode.capitalize()} mode is on. {MODES[mode][1]} Ian ends it with {exit_word}\"stop {mode}\" or /chat.")
    if isinstance(context, (int, float)) and context >= 60:
        notes.append(f"Context {context:.0f}% full: end with a Handoff line (a paste-ready prompt to continue in a fresh session).")
    if notes:
        return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": " ".join(notes)}}
    return None


def tool_failed(response):
    if not isinstance(response, dict):
        return False
    return (response.get("interrupted") is True or response.get("success") is False
            or response.get("is_error") is True
            or any(response.get(key) not in (None, 0, "0") for key in ("exit_code", "exitCode")))


def on_tool(payload, session_id):
    tool = payload.get("tool_name")
    tool_input = payload.get("tool_input") or {}
    if tool in EDIT_TOOLS:
        path = tool_input.get("file_path") or tool_input.get("notebook_path")
        if path:
            append(session_id, {"k": "edit", "path": str(path)})
    elif tool == "Bash":
        command = str(tool_input.get("command") or "")
        root = repo_root(payload.get("cwd") or ".")
        known = verify_commands(root) if root else []
        if CHECK.search(command) or any(c in command for c in known):
            failed = payload.get("hook_event_name") == "PostToolUseFailure" or tool_failed(payload.get("tool_response"))
            append(session_id, {"k": "check", "failed": failed})
    return None


def on_subagent(payload, session_id):
    agent = str(payload.get("agent_type") or "agent")[:40]
    if payload.get("hook_event_name") == "SubagentStart":
        append(session_id, {"k": "agent_start", "id": payload.get("agent_id"), "type": agent})
        return None
    record = {"k": "agent", "id": payload.get("agent_id"), "type": agent}
    verdict = VERDICT.search(str(payload.get("last_assistant_message") or ""))
    if verdict:
        record["verdict"] = "ship" if verdict.group(1).lower() == "ship" else f"{verdict.group(2) or '?'} issues"
    append(session_id, record)
    return None


def agents_line(turn):
    """`Agents   scout 20s · reviewer 1m (2 issues)`: subagents that finished this turn."""
    started = {r.get("id"): r["ts"] for r in turn if r.get("k") == "agent_start" and r.get("id")}
    parts = []
    for r in turn:
        if r.get("k") != "agent":
            continue
        took = r["ts"] - started[r["id"]] if r.get("id") in started else None
        part = r["type"] + (f" {duration(took)}" if took is not None else "")
        parts.append(part + (f" ({r['verdict']})" if r.get("verdict") else ""))
    running = len(started) - sum(1 for r in turn if r.get("k") == "agent" and r.get("id") in started)
    if running > 0:
        parts.append(f"{running} still running")
    return "Agents   " + " · ".join(parts) if parts else None


def on_stop(payload, session_id):
    # stop_hook_active: this stop follows our own nudge; the facts were already shown once.
    if os.environ.get("HARNESS_DEBRIEF") == "0" or payload.get("stop_hook_active"):
        return None
    rows = read_ledger(session_id)
    starts = [i for i, r in enumerate(rows) if r.get("k") == "turn"]
    if not starts:
        return None
    start = rows[starts[-1]]
    turn = rows[starts[-1] + 1:]
    now = time.time()
    cwd = payload.get("cwd") or "."
    root = repo_root(cwd)
    lines, touched = [], []

    if root:
        before, current = start.get("dirty") or {}, dirty(root)
        edited = set()
        for r in turn:
            if r.get("k") == "edit":
                try:
                    edited.add(str(Path(r["path"]).resolve().relative_to(root.resolve())))
                except (ValueError, OSError):
                    continue
        changed = {p for p, m in current.items() if before.get(p) != m}
        touched = sorted(changed | edited)
        if touched:
            lines.append(files_line(root, touched, numstat(root, touched)))
            last_edit = max([r["ts"] for r in turn if r.get("k") == "edit"] or [start["ts"]])
            lines.append(check_line(root, turn, last_edit))
            risky = [p for p in touched if RISK.search(p) or not (root / p).exists()]
            if risky:
                lines.append("Risk     " + " · ".join(risky[:MAX_FILES]))
    agents = agents_line(turn)
    if agents:
        lines.append(agents)
    if root:
        for extra in (tree_line(root, current), queue_line(root)):
            if extra:
                lines.append(extra)

    tokens = turn_tokens(payload.get("transcript_path"), start.get("offset"))
    lines.append(time_line(start, now, tokens, start.get("limits"), session_id))
    if not touched and any(r.get("k") == "check" for r in turn):
        lines.append(check_line(root, turn, start["ts"]))
    previous = [r for r in rows if r.get("k") == "stop"]
    if previous:
        total = sum(r.get("tokens") or 0 for r in previous) + (tokens or 0)
        files = {f for r in previous for f in r.get("files", [])} | set(touched)
        lines.append(f"Session  {len(previous) + 1} turns · {len(files)} files · ≈{short(total)} tokens")
    append(session_id, {"k": "stop", "tokens": tokens or 0, "files": touched})

    # Debrief facts are for building. A conversation turn (no edits, no checks) stays silent.
    built = touched or any(r.get("k") == "check" for r in turn)
    out = {"systemMessage": "\n".join(lines)} if built else ({"systemMessage": agents} if agents else {})
    if now - start["ts"] >= PING_AFTER:
        out["terminalSequence"] = f"\x1b]9;harness: turn done after {duration(now - start['ts'])}\x07"
    message = payload.get("last_assistant_message") or ""
    if touched and "Try next" not in message:
        out["hookSpecificOutput"] = {"hookEventName": "Stop", "additionalContext":
                                     "Files changed but your reply has no debrief. Add it now, short: Done / Why / ELI5 / "
                                     "Learn / Needs you / Next / Try next. Do not redo any work."}
    return out


def _prune():
    """Ledgers are temporary; drop any older than a week (crashed sessions skip SessionEnd)."""
    cutoff = time.time() - 7 * 86400
    for path in (data_dir() / "ledger").glob("*.jsonl"):
        try:
            if path.stat().st_mtime < cutoff:
                path.unlink()
        except OSError:
            continue


def main():
    if cursor():  # Cursor gets the card's debrief instruction only; its stop hook has no user-facing message.
        return 0
    payload = read_hook_input()
    session_id = payload.get("session_id")
    if not isinstance(session_id, str) or not session_id:
        return 0
    event = payload.get("hook_event_name")
    try:
        if event == "UserPromptSubmit":
            out = on_prompt(payload, session_id)
        elif event in ("PostToolUse", "PostToolUseFailure"):
            out = on_tool(payload, session_id)
        elif event in ("SubagentStart", "SubagentStop"):
            out = on_subagent(payload, session_id)
        elif event == "Stop":
            out = on_stop(payload, session_id)
        elif event == "SessionEnd":
            ledger_path(session_id).unlink(missing_ok=True)
            mode_path(session_id).unlink(missing_ok=True)
            out = None
        else:
            out = None
    except Exception:  # noqa: BLE001  a crashing hook blocks work; a missing debrief does not
        return 0
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(run_hook(main))
