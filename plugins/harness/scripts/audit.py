#!/usr/bin/env python3
"""Measure a repository's harness: guides (feedforward) and sensors (feedback).

Scripts measure, agents judge. This file only reports facts it can check
deterministically; the harness:audit skill decides what to do about them.

Usage: audit.py [PATH] [--json] [--all]
"""
import json
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import cave_dir, cave_project, dirty_count, read_events, repo_root  # noqa: E402
from profiles import classify  # noqa: E402

INSTRUCTION_FILES = ("AGENTS.md", "CLAUDE.md", ".cursor/rules", "GEMINI.md")
LONG_INSTRUCTIONS = 300


def _read(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _package_scripts(root):
    for manifest in [root / "package.json", *sorted(root.glob("*/package.json"))]:
        try:
            data = json.loads(_read(manifest))
        except ValueError:
            continue
        scripts = data.get("scripts") if isinstance(data, dict) else None
        if not isinstance(scripts, dict):
            continue
        prefix = ["npm"]
        if manifest.parent != root:
            prefix += ["--prefix", manifest.parent.name]
        for name, body in scripts.items():
            if not isinstance(body, str) or not body.strip() or not re.fullmatch(r"[\w:.-]+", name):
                continue
            parts = name.split(":")
            for kind in ("verify", "check", "test", "typecheck", "lint", "build"):
                if kind in (parts[0], parts[-1]):
                    yield kind, shlex.join(prefix + ["run", name])
                    break


def _make_targets(root):
    text = _read(root / "Makefile")
    return set(re.findall(r"^([A-Za-z][\w-]*)[ \t]*:(?![ \t]*=)", text, re.MULTILINE))


def verify_commands(root):
    """Discovery only. Running a command and assessing coverage are separate."""
    found = []
    targets = _make_targets(root)
    scripts = list(_package_scripts(root))
    for kind in ("verify", "check", "test", "typecheck", "lint", "build"):
        if kind in targets and kind != "build":
            found.append(f"make {kind}")
        found.extend(cmd for label, cmd in scripts if label == kind)
    pyproject = _read(root / "pyproject.toml")
    if "pytest" in pyproject or (root / "pytest.ini").exists() or (root / "tests").is_dir() and any((root / "tests").glob("test_*.py")):
        found.append("python3 -m pytest" if "pytest" in pyproject or (root / "pytest.ini").exists() else "python3 -m unittest discover tests")
    if (root / "Cargo.toml").exists():
        found.append("cargo test")
    if (root / "go.mod").exists():
        found.append("go test ./...")
    return found


SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", ".next", "__pycache__", "vendor"}
TEST_NAME = re.compile(r"(^test_.*\.py$|_test\.(py|go)$|\.(test|spec)\.[jt]sx?$)")


def has_tests(root, max_depth=4):
    """Bounded walk: never descend into dependency or build folders."""
    import os
    base = len(root.parts)
    for directory, dirs, files in os.walk(root):
        depth = len(Path(directory).parts) - base
        dirs[:] = [] if depth >= max_depth else [d for d in dirs if d not in SKIP_DIRS]
        if Path(directory).name in ("tests", "test", "__tests__") and files or any(TEST_NAME.search(f) for f in files):
            return True
    return False


def audit(path):
    root = repo_root(path) or Path(path).resolve()
    checks = []

    def check(category, name, ok, fix, detail=""):
        checks.append({"category": category, "name": name, "ok": bool(ok), "fix": fix, "detail": detail})

    # Guides: what the agent reads before acting.
    agents = root / "AGENTS.md"
    lines = len(_read(agents).splitlines())
    check("guides", "instruction file", any((root / f).exists() for f in INSTRUCTION_FILES),
          "Add a short AGENTS.md (aim ~100 lines) and a CLAUDE.md containing `@AGENTS.md`.")
    check("guides", "instructions stay short", lines <= LONG_INSTRUCTIONS,
          "Move rarely-needed sections into skills or linked docs; long files cost tokens every turn.",
          f"AGENTS.md has {lines} lines")
    claude = _read(root / "CLAUDE.md")
    check("guides", "Claude reads AGENTS.md", not agents.exists() or "@AGENTS.md" in claude,
          "Put `@AGENTS.md` in CLAUDE.md so Claude, Codex and Cursor share one source.")
    check("guides", "product intent written down",
          any((root / f).exists() for f in ("PRODUCT.md", "SPEC.md", "docs/PRODUCT.md", "specs", ".specify")),
          "Write PRODUCT.md (what it is, who for, what it must not do) before asking for features.")
    check("guides", "repo skills", any((root / d).is_dir() for d in (".claude/skills", ".agents/skills")),
          "Turn the workflow you repeat most into a skill (harness:compound helps).")
    profile = classify(root)
    check("guides", "profile known", profile["name"] != "unknown",
          "Write .harness/profile as one word: web, python, enterprise, or mixed. Declare enterprise when the product isolates tenants.",
          f"{profile['name']}, {profile['source']}")

    # Sensors: what tells the agent it was wrong.
    commands = verify_commands(root)
    check("sensors", "verify command", commands,
          "Add one command that runs tests+lint+types (e.g. `make verify`). Loops without it have no sensor.",
          ", ".join(commands[:4]))
    check("sensors", "tests exist", has_tests(root),
          "Add one test that fails when the most important behaviour breaks.")
    check("sensors", "CI", (root / ".github" / "workflows").is_dir() and any((root / ".github" / "workflows").iterdir()),
          "Add a GitHub Actions workflow that runs the verify command on every push.")
    settings = _read(root / ".claude" / "settings.json")
    check("sensors", "project hooks or deny rules", '"hooks"' in settings or '"deny"' in settings,
          "Enforce your most important prose rule with a hook; prose rules are rarely enforced.")

    # Loop + memory: how work compounds between sessions.
    check("memory", "incident→rule log", (root / ".harness" / "rules.md").exists(),
          "Run harness:compound after the next agent mistake to start .harness/rules.md.")
    check("memory", "handoff or decisions",
          any((root / f).exists() for f in ("docs/HANDOFF.md", "HANDOFF.md", "decisions", "docs/decisions", "docs/adr", "CHANGELOG.md")),
          "Keep a HANDOFF.md or decisions/ folder so a fresh context can resume.")
    gitignore = _read(root / ".gitignore")
    check("safety", "secrets ignored", ".env" in gitignore,
          "Add `.env` and `.env.*` to .gitignore.")

    events = [e for e in read_events() if str(e.get("root", "")) == str(root)]
    project = cave_project(root)
    passed = sum(c["ok"] for c in checks)
    return {
        "root": str(root),
        "cave_id": project["id"] if project else None,
        "score": f"{passed}/{len(checks)}",
        "dirty": dirty_count(root),
        "verify": commands,
        "loops": sorted(p.stem for p in (root / ".harness" / "loops").glob("*.md")) if (root / ".harness" / "loops").is_dir() else [],
        "events": {"guard_blocks": sum(e["kind"] == "guard" for e in events), "skills": sum(e["kind"] == "skill" for e in events)},
        "checks": checks,
    }


def format_report(result):
    out = [f"{result['root']}  score {result['score']}" + (f"  cave {result['cave_id']}" if result["cave_id"] else "")]
    for check in result["checks"]:
        mark = "ok " if check["ok"] else "GAP"
        detail = f" ({check['detail']})" if check["detail"] else ""
        out.append(f"  {mark} {check['category']:<7} {check['name']}{detail}")
    gaps = [c for c in result["checks"] if not c["ok"]]
    if gaps:
        out.append("Fixes, in order:")
        out.extend(f"  {i}. {c['fix']}" for i, c in enumerate(gaps, 1))
    out.append(f"Usage: {result['events']['guard_blocks']} guard blocks, {result['events']['skills']} skill runs recorded.")
    return "\n".join(out)


def portfolio():
    registry = cave_dir() / "registry" / "projects.json"
    projects = json.loads(registry.read_text(encoding="utf-8"))["projects"]
    rows = []
    for project in projects:
        path = (registry.parent.parent / project["path"]).resolve()
        if path.is_dir():
            result = audit(path)
            rows.append((project["id"], result["score"], len(result["verify"]) > 0))
    return rows


def main(argv):
    if "--all" in argv:
        for repo_id, score, has_verify in sorted(portfolio(), key=lambda r: int(r[1].split("/")[0])):
            print(f"{score:>6}  {'verify' if has_verify else 'NO VERIFY':<9}  {repo_id}")
        return 0
    paths = [a for a in argv if not a.startswith("--")]
    result = audit(Path(paths[0]) if paths else Path.cwd())
    print(json.dumps(result, indent=2) if "--json" in argv else format_report(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
