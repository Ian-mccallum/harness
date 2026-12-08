"""Copy the generic skill templates into a repo and fill them from PRODUCT.md.

Each skill is written once to .agents/skills/ (read by Codex and Cursor) and linked
from .claude/skills/ (read by Claude Code and Cursor), so every agent sees one copy.

A skill folder that already exists is never replaced. A copy that still has
"[fill in: ...]" blanks gets only those blanks filled once PRODUCT.md answers them.
"""
import json
import re
from pathlib import Path

from audit import verify_commands
from profiles import _has, _python_tests, _web

TEMPLATES = Path(__file__).resolve().parent.parent / "templates" / "skills"
CORE = ("brainstorm", "plan", "due-diligence", "security", "write-tests", "write-docs")
WEB = ("skill-ui", "skill-delight", "skill-marketing")
# PRODUCT.md label -> placeholder. Labels are what Ian answers at init.
FIELDS = {
    "What it is": "what",
    "Who it is for": "who",
    "Main event": "main_event",
    "Look and voice": "look",
    "Must not": "must_not",
}
PRODUCT_TEMPLATE = "# Product\n\n" + "".join(f"{label}:\n\n" for label in FIELDS)
BLANK = re.compile(r"\[fill in: ([^\]]+) in PRODUCT\.md\]")
SECTION = re.compile(r"\{\{#(\w+)\}\}\n(.*?)\{\{/\1\}\}\n", re.S)


def skill_homes(root):
    return (Path(root) / ".agents" / "skills", Path(root) / ".claude" / "skills")


def installed(root):
    return sorted({path.parent.name for home in skill_homes(root) for path in home.glob("*/SKILL.md")})


def default_skills(profile):
    return CORE + WEB if profile in ("web", "mixed") else CORE


def read_product(root):
    """Answers keyed by placeholder. A label's answer is the rest of its line, or the lines under it."""
    path = Path(root) / "PRODUCT.md"
    if not path.exists():
        return {}
    answers, current = {}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        label, sep, rest = line.partition(":")
        if sep and label.strip() in FIELDS:
            current = FIELDS[label.strip()]
            if rest.strip():
                answers[current] = rest.strip()
            continue
        if line.startswith("#"):
            current = None
        elif current and line.strip():
            answers[current] = (answers.get(current, "") + " " + line.strip().lstrip("-* ")).strip()
    return answers


def _stack(root):
    found = []
    pkg = root / "package.json"
    if pkg.exists():
        try:
            data = json.loads(pkg.read_text(encoding="utf-8"))
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
        except (ValueError, AttributeError, TypeError):
            deps = {}
        names = (("next", "Next.js"), ("react", "React"), ("vue", "Vue"), ("svelte", "Svelte"),
                 ("astro", "Astro"), ("vite", "Vite"), ("tailwindcss", "Tailwind"), ("typescript", "TypeScript"))
        found += [label for dep, label in names if dep in deps]
        found = found or ["JavaScript"]
    elif _web(root):
        found.append("Web")
    if _has(root, ("pyproject.toml", "requirements.txt", "setup.py", "Pipfile")) or _python_tests(root):
        found.append("Python")
    return " + ".join(found) or "[fill in: stack]"


def _first_dir(root, options, fallback):
    return next((name for name in options if (root / name.rstrip("/")).is_dir()), fallback)


def values(root):
    root = Path(root)
    commands = verify_commands(root)
    verify = commands[0] if commands else "[verification missing — define a project check]"
    tests = [c for c in commands if "test" in c and c != "make verify"]
    found = {
        "project": root.name,
        "stack": _stack(root),
        "ui_dir": _first_dir(root, ("src/components/", "frontend/src/components/", "components/", "app/", "src/"), "src/"),
        "docs_dir": _first_dir(root, ("docs/", "documentation/"), "docs/"),
        "verify": verify,
        "test_cmd": tests[0] if tests else verify,
    }
    labels = {key: label for label, key in FIELDS.items()}
    product = read_product(root)
    for key, label in labels.items():
        found[key] = product.get(key) or f"[fill in: {label} in PRODUCT.md]"
    return found


def tags(root, profile):
    active = {profile}
    if profile in ("web", "mixed") or _web(root):
        active.add("web")
    if profile in ("python", "mixed") or _has(root, ("pyproject.toml", "requirements.txt", "setup.py", "Pipfile")):
        active.add("python")
    return active


def render(text, filled, active):
    text = SECTION.sub(lambda m: m.group(2) if m.group(1) in active else "", text)
    return re.sub(r"\{\{(\w+)\}\}", lambda m: filled.get(m.group(1), m.group(0)), text)


def refill(text, filled):
    """Swap blanks that PRODUCT.md now answers. Everything else in the copy stays as Ian left it."""
    by_label = {label: filled[key] for label, key in FIELDS.items() if not BLANK.fullmatch(filled[key])}
    return BLANK.sub(lambda m: by_label.get(m.group(1), m.group(0)), text)


def destination_problem(root, profile, names):
    """Check both copy and refill locations before any starter files are written."""
    for name in default_skills(profile) if names is None else names:
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
            return f"Invalid skill name: {name}"
        for home in skill_homes(root):
            path = home / name / "SKILL.md"
            if not path.resolve().is_relative_to(root):
                return f"Review linked skill outside the project: {path}"
    return None


def install(root, profile, names=None):
    """Returns (written, filled, kept, unknown) skill names."""
    root = Path(root)
    filled = values(root)
    active = tags(root, profile)
    written, refilled, kept, unknown = [], [], [], []
    for name in names if names is not None else default_skills(profile):
        template = TEMPLATES / name / "SKILL.md"
        if not template.exists():
            unknown.append(name)
            continue
        target = next((home / name / "SKILL.md" for home in skill_homes(root) if (home / name / "SKILL.md").exists()), None)
        if target:
            old = target.read_text(encoding="utf-8")
            new = refill(old, filled)
            if new != old:
                target.write_text(new, encoding="utf-8")
                refilled.append(name)
            else:
                kept.append(name)
            continue
        target = root / ".agents" / "skills" / name / "SKILL.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(template.read_text(encoding="utf-8"), filled, active), encoding="utf-8")
        link = root / ".claude" / "skills" / name
        if not link.exists() and not link.is_symlink():
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(Path("..") / ".." / ".agents" / "skills" / name, target_is_directory=True)
        written.append(name)
    return written, refilled, kept, unknown


def blanks(root):
    """PRODUCT.md labels still unanswered in any installed skill."""
    missing = set()
    for name in installed(root):
        for home in skill_homes(root):
            path = home / name / "SKILL.md"
            if path.exists():
                missing.update(BLANK.findall(path.read_text(encoding="utf-8")))
                break
    return [label for label in FIELDS if label in missing]
