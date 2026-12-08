#!/usr/bin/env python3
"""Write the harness starter for a new repo, without touching files that already exist.

Usage: init.py [--preview] [web|python|enterprise|mixed] [--skills=a,b|none] [PATH]
       init.py skills [--skills=a,b] [PATH]   fill skill blanks after PRODUCT.md is answered

An empty folder cannot be classified. Pass the profile word.
An existing project only gains a profile file when it does not have one.
Skill templates are copied into .agents/skills/ once (linked from .claude/skills/); later runs only fill their blanks.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import verify_commands  # noqa: E402
from common import cave_project, repo_root  # noqa: E402
from profiles import PROFILES, _has, _python_tests, _web, classify  # noqa: E402
import skills  # noqa: E402
import policy

SENSORS = {
    "web": "Use the changed page. A render is not done.",
    "python": "Add a test that fails before the fix and passes after.",
    "enterprise": "Add a test that fails if one tenant can see another tenant's data.",
    "mixed": "Run the verify command. A UI change still needs the changed page used.",
}


def parse(argv):
    """Returns (mode, profile, path, skill names or None for the profile default, error)."""
    mode, profile, names, paths = "init", None, None, []
    for arg in argv:
        if arg == "skills" and mode == "init" and not paths and profile is None:
            mode = "skills"
        elif arg.startswith("--skills="):
            value = arg.split("=", 1)[1]
            names = [] if value == "none" else [n.strip() for n in value.split(",") if n.strip()]
        elif arg in PROFILES and profile is None:
            profile = arg
        else:
            paths.append(arg)
    if len(paths) > 1:
        return None, None, None, None, "Pass one folder, and optionally one profile word."
    return mode, profile, Path(paths[0]).expanduser() if paths else Path.cwd(), names, None


def verify_recipe(root, profile):
    web = _web(root)
    python = _has(root, ("pyproject.toml", "requirements.txt", "setup.py", "pytest.ini", "Pipfile")) or _python_tests(root)
    if profile == "mixed" or (web and python):
        return "python3 -m pytest && npm test"
    if profile == "web" or web:
        return "npm test"
    return "python3 -m pytest"


def init_repo(root, profile=None, names=None, *, preview=False):
    root = Path(root).expanduser().resolve()
    found = classify(root)
    choice = profile or found["name"]
    if choice not in PROFILES:
        return {"ok": False, "text": "Say which kind of project: web, python, enterprise, or mixed."}
    profile_path = root / ".harness/profile"
    if profile_path.exists() and (found["source"] != "declared" or found["name"] != choice):
        return {"ok": False, "text": "Profile conflict. Review .harness/profile before changing it."}

    # Plan against existing files. Preview uses exactly the same decisions as apply.
    declaration = root / policy.FILE
    configured = declaration.exists() or declaration.is_symlink()
    if configured:
        if declaration.resolve() != declaration:
            return {"ok": False, "text": "Review linked project policy before setup."}
        project = policy.load(declaration)
    commands = verify_commands(root)
    new_instructions = not (root / "AGENTS.md").exists()
    starter = not configured and new_instructions and not commands and not (root / "Makefile").exists()
    files = {profile_path: choice + "\n"}
    if starter:
        files[root / "Makefile"] = "# Harness starter. Configure and exercise the required tests.\n.PHONY: verify\nverify:\n\t" + verify_recipe(root, choice) + "\n"
        commands = ["make verify"]
    check = " · ".join(commands) if commands else "missing — define a project check"
    if configured:
        check += f"\nAlso resolve {policy.FILE} across all affected paths. Retain project floors."
    if new_instructions:
        agents = (f"# Agents\n\nProfile: {choice}\nVerification candidates (confirm coverage): {check}\n"
                  "Verify every code change on final inputs. Report missing or failing checks.\n"
                  "Leave alone: .env, and anything PRODUCT.md forbids.\n")
        if choice == "enterprise":
            agents += "A test that stays inside one tenant does not prove isolation.\n"
        files.update({root / "PRODUCT.md": skills.PRODUCT_TEMPLATE, root / "AGENTS.md": agents,
                      root / "CLAUDE.md": "@AGENTS.md\n"})
    ignore = root / ".gitignore"
    existing = ignore.read_bytes() if ignore.exists() else b""
    missing = [x for x in (b".env", b".env.*") if x not in existing.splitlines()]
    ancestor = root
    while not ancestor.exists():
        ancestor = ancestor.parent
    new_git = repo_root(ancestor) is None
    paths = [p for p in files if not p.exists()]
    created = (["git"] if new_git else []) + [str(p.relative_to(root)) for p in paths]
    kept = [str(p.relative_to(root)) for p in files if p.exists()]
    if not new_instructions:
        kept.append("AGENTS.md")
    if missing:
        created.append(".gitignore (append missing entries)")
    for path in [*paths, ignore]:
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            return {"ok": False, "text": f"Review linked destination before init: {path}"}

    problem = skills.destination_problem(root, choice, names)
    if problem:
        return {"ok": False, "text": problem}
    lines = [f"Profile: {choice}.", "Verification candidates (not run): " + check]
    if configured:
        lines.append("Declared project " + project["project"] + ". Always require " + ", ".join(project["always"]))
        lines.append("Resolve additional scopes with policy.py ROOT PATH... before work and on the final diff.")
    if starter:
        lines.append("Unconfigured starter recipe: " + verify_recipe(root, choice))
    if not new_instructions:
        instructions = (root / "AGENTS.md").read_text(encoding="utf-8", errors="replace")
        if "make verify" in instructions and "make verify" not in commands:
            lines.append("Review existing AGENTS.md. Its make verify was not detected.")
        absent = [name for name in ("PRODUCT.md", "CLAUDE.md") if not (root / name).exists()]
        if absent:
            lines.append("Existing instructions retained. Optional files missing: " + ", ".join(absent))
    if kept:
        lines.append("Preserve: " + ", ".join(kept))
    if preview:
        lines.append("Would write: " + (", ".join(created) or "no starter files"))
        selected = skills.default_skills(choice) if names is None else names
        for name in selected:
            if not (skills.TEMPLATES / name / "SKILL.md").is_file():
                lines.append("Unknown skill: " + name)
            elif name in skills.installed(root):
                lines.append("Preserve skill (fill answered blanks only): " + name)
            else:
                lines.append("Copy project skill and link if absent: " + name)
    else:
        root.mkdir(parents=True, exist_ok=True)
        if new_git:
            subprocess.run(["git", "init", "-q", str(root)], check=True)
        for path in paths:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8") as handle:
                handle.write(files[path])
        if missing:
            with ignore.open("ab") as handle:
                if existing and not existing.endswith(b"\n"):
                    handle.write(b"\n")
                handle.write(b"\n".join(missing) + b"\n")
        lines.append("Wrote: " + (", ".join(created) or "no starter files"))
        lines += skill_lines(root, choice, names)
    lines.append(SENSORS[choice])
    lines.append("Cave already lists this repo." if cave_project(root) else "Cave does not know which business this serves yet.")
    return {"ok": True, "text": "\n".join(lines)}


def skill_lines(root, profile, names=None):
    written, refilled, kept, unknown = skills.install(root, profile, names)
    lines = []
    if written:
        lines.append("Skills copied to .agents/skills/ (linked from .claude/skills/): " + ", ".join(written) + ".")
    if refilled:
        lines.append("Skill blanks filled: " + ", ".join(refilled) + ".")
    if kept:
        lines.append("Skills left as they are: " + ", ".join(kept) + ".")
    if unknown:
        lines.append("No template for: " + ", ".join(unknown) + ". Templates: " + ", ".join(skills.CORE + skills.WEB) + ".")
    missing = skills.blanks(root)
    if missing:
        lines.append("Answer in PRODUCT.md, then run init.py skills: " + ", ".join(missing) + ".")
    return lines


def fill_skills(root, names=None):
    root = Path(root).expanduser().resolve()
    if not root.is_dir():
        return {"ok": False, "text": f"No folder at {root}."}
    profile = classify(root)["name"]
    if profile not in PROFILES:
        return {"ok": False, "text": "Run init first, or pass a profile word."}
    if names is None:
        names = [name for name in skills.installed(root) if (skills.TEMPLATES / name).is_dir()] or None
    problem = skills.destination_problem(root, profile, names)
    if problem:
        return {"ok": False, "text": problem}
    return {"ok": True, "text": "\n".join(skill_lines(root, profile, names) or ["No skills to fill."])}


def main(argv):
    preview = "--preview" in argv
    mode, profile, path, names, error = parse([a for a in argv if a != "--preview"])
    if preview and mode == "skills":
        error = "--preview covers project init only. No skills changed."
    if error:
        print(error, file=sys.stderr)
        return 2
    try:
        result = fill_skills(path, names) if mode == "skills" else init_repo(path, profile, names, preview=preview)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"Could not init: {exc}", file=sys.stderr)
        return 1
    print(result["text"], file=sys.stdout if result["ok"] else sys.stderr)
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
