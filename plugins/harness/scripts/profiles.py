#!/usr/bin/env python3
"""Classify a repo so the same harness loads the right sensor.

The anatomy does not change. The profile only chooses which check can prove
done, and it refuses to guess when the checkout has no recognizable shape.
Declaration in `.harness/profile` wins over detection.
"""
import json
import os
import sys
from pathlib import Path

PROFILES = ("web", "python", "enterprise", "mixed")
WEB_FILES = (
    "package.json", "astro.config.mjs", "astro.config.ts", "next.config.js",
    "next.config.mjs", "next.config.ts", "vite.config.ts", "vite.config.js", "index.html",
)
PYTHON_FILES = ("pyproject.toml", "requirements.txt", "setup.py", "pytest.ini", "Pipfile")
INTENT_FILES = ("AGENTS.md", "PRODUCT.md", "CLAUDE.md", "docs/PRODUCT.md")
TENANT_TEXT = ("multi-tenant", "multitenant", "tenant_id", "tenantid", "row-level security", "row level security")
SKIP = {".git", "node_modules", ".venv", "venv", "dist", "build", ".next", "__pycache__", "vendor"}

LINES = {
    "web": "Profile: web ({source}). Sensor: exercise the changed user flow. A render is not done.",
    "python": "Profile: python ({source}). Sensor: a test that fails before the fix and passes after.",
    "enterprise": "Profile: enterprise ({source}). Sensor: a cross-tenant test. A single-tenant pass is not isolation.",
    "mixed": "Profile: mixed ({source}). Sensor: the verify command; UI changes still need the changed flow.",
    "unknown": "Profile: unknown. Write .harness/profile as web, python, enterprise, or mixed before a long loop.",
}


def declared(root):
    path = Path(root) / ".harness" / "profile"
    if not path.is_file():
        return None
    for token in path.read_text(encoding="utf-8", errors="replace").lower().replace(":", " ").split():
        if token in PROFILES:
            return token
    return None


def _has(root, names):
    return any((Path(root) / name).exists() for name in names)


def _web(root):
    """Root markers, or a package.json one directory down (dashboard/, frontend/)."""
    root = Path(root)
    if _has(root, WEB_FILES):
        return True
    return any(path.name == "package.json" for path in root.glob("*/package.json"))


def _python_tests(root):
    root = Path(root)
    return any(root.glob("test_*.py")) or any((root / "tests").glob("test_*.py"))


def tenant_signal(root):
    """True when intent docs or a shallow filename say this repo isolates tenants.

    README is ignored on purpose: a marketing site can say "multi-tenant"
    without having a tenant boundary in the software.
    """
    root = Path(root)
    for name in INTENT_FILES:
        path = root / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")[:12000].lower()
        if any(needle in text for needle in TENANT_TEXT):
            return True
    base = len(root.parts)
    seen = 0
    for directory, dirs, files in os.walk(root):
        depth = len(Path(directory).parts) - base
        dirs[:] = [] if depth >= 3 else [d for d in dirs if d not in SKIP and not d.startswith(".")]
        for filename in files:
            seen += 1
            if "tenant" in filename.lower():
                return True
            if seen > 800:
                return False
    return False


def classify(root):
    root = Path(root)
    choice = declared(root)
    source = "declared"
    if choice is None:
        source = "detected"
        web, python = _web(root), _has(root, PYTHON_FILES) or _python_tests(root)
        if tenant_signal(root):
            choice = "enterprise"
        elif web and python:
            choice = "mixed"
        elif web:
            choice = "web"
        elif python:
            choice = "python"
        else:
            choice, source = "unknown", "none"
    line = LINES[choice].format(source=source) if "{source}" in LINES[choice] else LINES[choice]
    return {"name": choice, "source": source, "line": line}


def main(argv):
    print(json.dumps(classify(Path(argv[0]).resolve() if argv else Path.cwd()), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
