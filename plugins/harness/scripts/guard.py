#!/usr/bin/env python3
"""PreToolUse guard for Bash: block commands that destroy uncommitted work or history.

Enforces Ian's standing rule "preserve uncommitted work" as code instead of prose.
Each denial names the safe alternative so the agent can continue on its own.
Every decision is logged so rules that never fire can be retired.
"""
import json
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import run_hook, cursor, deny, dirty_count, log_event, read_hook_input, repo_root  # noqa: E402

SEPARATORS = re.compile(r"\s*(?:&&|\|\||;|\||\n)\s*")
DANGEROUS_RM_TARGETS = {"/", "/*", "~", "~/", "~/*", "$HOME", "$HOME/", "${HOME}", "..", "../", "*", ".", "./"}


def segments(command):
    for part in SEPARATORS.split(command):
        try:
            words = shlex.split(part)
        except ValueError:
            words = part.split()
        # Strip leading env assignments and sudo so `FOO=1 git ...` is still seen.
        while words and (re.match(r"^\w+=", words[0]) or words[0] in ("sudo", "command", "exec")):
            words = words[1:]
        if words:
            yield words


def git_args(words, cwd):
    """Resolve explicit Git directory changes without executing any supplied options."""
    if Path(words[0]).name != "git":
        return [], cwd
    args, i = words[1:], 0
    unknown_tree = False
    while i < len(args) and args[i].startswith("-"):
        opt = args[i]
        if opt.startswith("-C"):
            target = opt[2:] or (args[i+1] if i+1 < len(args) else "")
            cwd = Path(cwd) / target
        if opt.split("=")[0] in ("--git-dir", "--work-tree"):
            unknown_tree = True
        i += 2 if opt in ("-C", "-c", "--git-dir", "--work-tree") else 1
    return args[i:], None if unknown_tree else cwd


def check(words, cwd):
    args, tree = git_args(words, cwd)
    if args:
        sub, rest = args[0], args[1:]
        if sub == "push" and any(a in ("--force", "-f") or re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", a) for a in rest) \
                and not any(a.startswith("--force-with-lease") or a.startswith("--force-if-includes") for a in rest):
            return "Plain force push can overwrite others' commits. Use `git push --force-with-lease` instead."
        if sub == "push" and any(a.startswith("+") for a in rest):
            return "A `+refspec` push is a force push. Use `git push --force-with-lease` instead."
        discards = (
            (sub == "reset" and "--hard" in rest)
            or (sub == "clean" and any(re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", a) or a == "--force" for a in rest))
            or (sub == "checkout" and ("." in rest or "--" in rest and rest[-1] in (".", "--")))
            or (sub == "restore" and "--staged" not in rest and any(a in (".", ":/") for a in rest))
            or (sub == "stash" and rest[:1] in (["drop"], ["clear"]))
        )
        if not discards:
            return None
        count = dirty_count(tree, timeout=0.25) if tree is not None else None
        if count is None:
            return "Cannot establish working tree status. Inspect it before discarding changes."
        if count:
            return ("This would discard uncommitted work in a dirty tree. Preserve it first with "
                    "`git stash push -u -m \"harness: before <action>\"` or commit to a branch, then retry.")
        return None
    if Path(words[0]).name == "rm" and any(re.fullmatch(r"-[a-zA-Z]*[rR][a-zA-Z]*", a) or a == "--recursive" for a in words[1:]):
        targets = [a for a in words[1:] if not a.startswith("-")]
        home = str(Path.home())
        root = repo_root(cwd)
        for target in targets:
            try:
                resolved = (Path(cwd) / Path(target).expanduser()).resolve() if not target.startswith("$") else None
            except (OSError, RuntimeError, ValueError):
                resolved = None
            if target in DANGEROUS_RM_TARGETS or (resolved and str(resolved) in ("/", home)) \
                    or (resolved and root and resolved == root) or (resolved and str(resolved) == str(Path(home) / "Coding")):
                return f"Refusing recursive delete of `{target}`. Delete specific paths instead."
    return None


def main():
    payload = read_hook_input()
    if payload.get("tool_name") != "Bash":
        return 0
    command = payload.get("tool_input", {}).get("command", "")
    if not isinstance(command, str):
        return 0
    cwd = payload.get("cwd") or "."
    for words in segments(command):
        reason = check(words, cwd)
        if reason:
            log_event("guard", root=str(repo_root(cwd) or cwd), command=command[:200], reason=reason)
            print(json.dumps(deny(f"harness guard: {reason}")))
            return 0
    if cursor():
        print(json.dumps({"permission": "allow"}))
    return 0


if __name__ == "__main__":
    sys.exit(run_hook(main, guard=True))
