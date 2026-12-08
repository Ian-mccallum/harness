#!/usr/bin/env python3
"""Small, bounded orientation card shared by the three clients."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import verify_commands
from common import cave_project, dirty_count, git, read_hook_input, repo_root, run_hook, session_context
from profiles import classify

LIMIT = 900
WORKFLOW = Path(__file__).resolve().parents[1] / "WORKFLOW.md"


def active_loops(root):
    return sorted(p.stem for p in (root / ".harness/loops").glob("*.md")
                  if "status: active" in p.read_text(encoding="utf-8", errors="replace"))


def card(cwd):
    root = repo_root(cwd)
    if root is None:
        return None
    count = dirty_count(root, timeout=0.25)
    state = "status unknown" if count is None else f"{count} uncommitted paths"
    branch = git(root, "branch", "--show-current") or "detached/unknown"
    identity = f"{root.name} on {branch}"
    if len(identity) > 90:
        identity = "see git status for repo and branch"
    pointer = str(WORKFLOW)
    if len(pointer) > 180:
        pointer = "WORKFLOW.md at the installed harness plugin root"
    lines = [
        f"[harness] {identity}, {state}. Preserve work.",
        classify(root)["line"],
        f"Before changes read verification and approval rules in {pointer}",
        "Routine reversible work may proceed. Get explicit approval for consequential actions. "
        "Verify every code change on final inputs. Missing evidence stays open. Review is separate.",
        "Scout wide reads. Use reviewer for non-trivial work. Answer first. After edits include "
        "Done / Why / ELI5 / Learn / Needs you / Next / Try next / Handoff.",
    ]
    loops = active_loops(root)
    if loops:
        lines.append(f"{len(loops)} active in .harness/loops/")
    if (root / ".harness/rules.md").exists():
        lines.append("Incidents in .harness/rules.md")
    commands = verify_commands(root)
    lines.append("Check candidates in repo (harness:audit)." if commands else "No verify command found. Use harness:audit.")
    project = cave_project(root)
    if project:
        lines.append("Cave via cave_repo.")
    # Keep mandatory guidance intact. Replace optional fields only when they fit.
    if len("\n".join(lines)) > LIMIT:
        lines[0] = f"[harness] See git status, {state}. Preserve work."

    def replace_if_fits(index, value):
        if len("\n".join(lines)) - len(lines[index]) + len(value) <= LIMIT:
            lines[index] = value
            return True
        return False

    for n in range(min(3, len(commands)), 0, -1):
        if replace_if_fits(-2 if project else -1, "Check candidates: " + " · ".join(commands[:n])):
            break
    if project:
        replace_if_fits(-1, f"Cave {project.get('id', '')} via cave_show {project.get('group', '')} or harness:cave-context.")
    text = "\n".join(lines)
    for name in loops:
        extra = f"\n.harness/loops/{name}.md"
        if len(text) + len(extra) > LIMIT:
            break
        text += extra
    return text


def main():
    text = card(read_hook_input().get("cwd") or ".")
    if text:
        print(json.dumps(session_context(text)))
    return 0


if __name__ == "__main__":
    sys.exit(run_hook(main))
