"""Install only neutral tools in a new version directory. No client or home edits."""

import argparse
import shutil
import tempfile
from pathlib import Path

FILES = (
    "scripts/policy.py",
    "scripts/handoff.py",
    "scripts/verify_candidate.py",
    "SHARED.md",
    "VERIFICATION.md",
    "examples/astro.json",
    "examples/automation.json",
    "examples/saas.json",
    "examples/stateful.json",
    "examples/agents.json",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    dest = parser.parse_args().destination.absolute()
    source = Path(__file__).resolve().parents[1]
    if dest.exists() or dest.is_symlink():
        parser.error("use a new destination")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "tools"
        for name in FILES:
            src = source / name
            if src.resolve() != src or not src.is_file():
                parser.error(f"expected regular file {name}")
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, target)
        stage.rename(dest)


if __name__ == "__main__":
    main()
