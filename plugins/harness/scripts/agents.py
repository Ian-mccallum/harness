#!/usr/bin/env python3
"""Wire the harness into Codex and Cursor, which don't load Claude Code plugins.

Usage: agents.py [install|status] [--home PATH]

install adds what is missing and never removes anything:
  Codex   ~/.codex/hooks.json (session card + guard), [mcp_servers.cave] in ~/.codex/config.toml,
          ~/.codex/skills/<harness skill> links (Cursor reads these too)
  Claude  ~/.claude/skills/<personal skill> links, so /next, /n, /brainstorm... need no harness: prefix
  Cursor  ~/.cursor/hooks.json (session card + guard), cave in ~/.cursor/mcp.json
Hooks point at this checkout, so edits here are live in both agents without a reinstall.
"""
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
SKILLS = SCRIPTS.parent / "skills"
# Unprefixed commands (/next, /n, /brainstorm, ...). Plugin skills are always /harness:<name>.
PERSONAL = SCRIPTS.parent / "personal-skills"
# Subagents (scout, reviewer). Linked by file into ~/.claude/agents; a repo's .claude/agents/<same name>.md overrides them.
AGENTS = SCRIPTS.parent / "personal-agents"


def _skills(*folders):
    return sorted(p for folder in folders if folder.is_dir() for p in folder.iterdir() if (p / "SKILL.md").exists())


def _cmd(script, *flags):
    return " ".join(["python3", str(SCRIPTS / script), *flags])


def _load(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except FileNotFoundError:
        return {}
    except (ValueError, OSError):
        return None


def _save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _has_command(entries, script):
    return script in json.dumps(entries)


def codex_hooks(home):
    path = home / ".codex" / "hooks.json"
    data = _load(path)
    if data is None:
        return f"left alone: {path} is not valid JSON"
    hooks = data.setdefault("hooks", {})
    wanted = {
        "SessionStart": ("session_context.py", {"matcher": "startup|resume|clear|compact",
                                                "hooks": [{"type": "command", "command": _cmd("session_context.py"), "timeout": 10}]}),
        "PreToolUse": ("guard.py", {"matcher": "^Bash$",
                                     "hooks": [{"type": "command", "command": _cmd("guard.py"), "timeout": 10}]}),
    }
    added = []
    for event, (script, entry) in wanted.items():
        if not _has_command(hooks.get(event, []), script):
            hooks.setdefault(event, []).append(entry)
            added.append(event)
    if not added:
        return None
    _save(path, data)
    return f"{path}: added {', '.join(added)}. Approve them once with /hooks in Codex."


def codex_mcp(home):
    path = home / ".codex" / "config.toml"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if "[mcp_servers.cave]" in text:
        return None
    block = f'\n[mcp_servers.cave]\ncommand = "python3"\nargs = ["{SCRIPTS / "cave_mcp.py"}"]\n'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + ("" if text.endswith("\n") or not text else "\n") + block, encoding="utf-8")
    return f"{path}: added [mcp_servers.cave]"


def link_skills(folder, skills):
    added, blocked = [], []
    for skill in skills:
        link = folder / skill.name
        if link.is_symlink() and link.resolve() == skill.resolve():
            continue
        if link.exists() or link.is_symlink():
            blocked.append(skill.name)
            continue
        folder.mkdir(parents=True, exist_ok=True)
        link.symlink_to(skill, target_is_directory=skill.is_dir())
        added.append(skill.name)
    lines = []
    if added:
        lines.append(f"{folder}: linked {', '.join(added)}")
    if blocked:
        lines.append(f"{folder}: not linked, something else is there: {', '.join(blocked)}")
    return "\n".join(lines) or None


def codex_skills(home):
    return link_skills(home / ".codex" / "skills", _skills(SKILLS, PERSONAL))


def claude_skills(home):
    return link_skills(home / ".claude" / "skills", _skills(PERSONAL))


def _agents():
    return sorted(AGENTS.glob("*.md")) if AGENTS.is_dir() else []


def claude_agents(home):
    return link_skills(home / ".claude" / "agents", _agents())


def cursor_hooks(home):
    path = home / ".cursor" / "hooks.json"
    data = _load(path)
    if data is None:
        return f"left alone: {path} is not valid JSON"
    data.setdefault("version", 1)
    hooks = data.setdefault("hooks", {})
    wanted = {"sessionStart": "session_context.py", "beforeShellExecution": "guard.py"}
    added = []
    for event, script in wanted.items():
        if not _has_command(hooks.get(event, []), script):
            hooks.setdefault(event, []).append({"command": _cmd(script, "--cursor")})
            added.append(event)
    if not added:
        return None
    _save(path, data)
    return f"{path}: added {', '.join(added)}"


def cursor_mcp(home):
    path = home / ".cursor" / "mcp.json"
    data = _load(path)
    if data is None:
        return f"left alone: {path} is not valid JSON"
    servers = data.setdefault("mcpServers", {})
    if "cave" in servers:
        return None
    servers["cave"] = {"command": "python3", "args": [str(SCRIPTS / "cave_mcp.py")]}
    _save(path, data)
    return f"{path}: added cave"


STEPS = (claude_skills, claude_agents, codex_hooks, codex_mcp, codex_skills, cursor_hooks, cursor_mcp)


def install(home):
    return [line for line in (step(home) for step in STEPS) if line]


def status(home):
    rows = [
        ("Claude personal skills", all((home / ".claude" / "skills" / p.name).is_symlink() for p in _skills(PERSONAL))),
        ("Claude subagents", all((home / ".claude" / "agents" / p.name).is_symlink() for p in _agents())),
        ("Codex hooks", _has_command(_load(home / ".codex" / "hooks.json") or {}, "guard.py")),
        ("Codex cave MCP", "[mcp_servers.cave]" in ((home / ".codex" / "config.toml").read_text(encoding="utf-8")
                                                   if (home / ".codex" / "config.toml").exists() else "")),
        ("Codex skill links", all((home / ".codex" / "skills" / p.name).is_symlink() for p in _skills(SKILLS, PERSONAL))),
        ("Cursor hooks", _has_command(_load(home / ".cursor" / "hooks.json") or {}, "guard.py")),
        ("Cursor cave MCP", "cave" in (_load(home / ".cursor" / "mcp.json") or {}).get("mcpServers", {})),
    ]
    return [f"{'ok     ' if ok else 'missing'} {name}" for name, ok in rows]


def main(argv):
    home = Path.home()
    if "--home" in argv:
        home = Path(argv[argv.index("--home") + 1]).expanduser()
    if "status" in argv:
        print("\n".join(status(home)))
        return 0
    lines = install(home)
    print("\n".join(lines) if lines else "Codex and Cursor already have the harness.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
