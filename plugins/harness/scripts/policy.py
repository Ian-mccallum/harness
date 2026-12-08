"""Explain additive project obligations. Never execute discovered commands."""

import argparse
import fnmatch
import json
import subprocess
from functools import lru_cache
from pathlib import Path

FILE = ".harness/project.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(items):
    result = {}
    for k, v in items:
        require(k not in result, f"duplicate key {k}")
        result[k] = v
    return result


def strings(items):
    return isinstance(items, list) and all(isinstance(x, str) and x.strip() for x in items)


def relative(path, pattern=False):
    require(
        isinstance(path, str)
        and path
        and "\\" not in path
        and all(x not in ("", ".", "..") for x in path.split("/")),
        f"invalid path {path!r}",
    )
    if pattern:
        require(all("**" not in x or x == "**" for x in path.split("/")), "use ** as a whole segment")


def matches(pattern, path):
    parts, names = pattern.split("/"), path.split("/")

    @lru_cache(None)
    def match(i, j):
        if i == len(parts):
            return j == len(names)
        if parts[i] == "**":
            return match(i + 1, j) or (j < len(names) and match(i, j + 1))
        return j < len(names) and fnmatch.fnmatchcase(names[j], parts[i]) and match(i + 1, j + 1)

    return match(0, 0)


def load(path):
    return parse(path.read_bytes())


def parse(data):
    p = json.loads(data, object_pairs_hook=unique)
    allowed = {"schema", "project", "checks", "always", "scopes", "capabilities", "context"}
    require(
        isinstance(p, dict)
        and not set(p) - allowed
        and type(p.get("schema")) is int
        and p["schema"] == 1,
        "unsupported schema or field",
    )
    require(strings([p.get("project")]), "missing project")
    for field in ("capabilities", "context"):
        require(strings(p.get(field, [])), f"invalid {field}")
    checks = p.get("checks")
    require(isinstance(checks, dict) and checks, "missing checks")
    for key, spec in checks.items():
        require(
            key.strip()
            and isinstance(spec, dict)
            and not set(spec) - {"cwd", "argv"}
            and spec.get("argv")
            and strings(spec["argv"]),
            f"invalid check {key}",
        )
        if spec.get("cwd", ".") != ".":
            relative(spec["cwd"])
    require(
        strings(p.get("always")) and p["always"] and set(p["always"]) <= checks.keys(),
        "always needs at least one known check",
    )
    require(isinstance(p.get("scopes", []), list), "invalid scopes")
    for scope in p.get("scopes", []):
        require(
            isinstance(scope, dict)
            and not set(scope) - {"paths", "require", "approval"}
            and strings(scope.get("paths"))
            and scope["paths"]
            and strings(scope.get("require", []))
            and strings(scope.get("approval", []))
            and set(scope.get("require", [])) <= checks.keys(),
            "invalid scope or unknown check",
        )
        for pattern in scope["paths"]:
            relative(pattern, True)
    return p


def resolve(p, paths):
    for path in paths:
        relative(path)
    checks, roles, reasons = set(p["always"]), set(), []
    for scope in p.get("scopes", []):
        hits = sorted(x for x in paths if any(matches(g, x) for g in scope["paths"]))
        if hits:
            checks.update(scope.get("require", []))
            roles.update(scope.get("approval", []))
            reasons.append(dict(scope, matched=hits))
    return {
        "project": p["project"],
        "always": p["always"],
        "checks": sorted(checks),
        "commands": {k: p["checks"][k] for k in sorted(checks)},
        "approval": sorted(roles),
        "reasons": reasons,
        "context": p.get("context", []),
        "capabilities": p.get("capabilities", []),
    }


def working_plan(root, paths, base=None, extra=(), reviewers=()):
    root = root.resolve(strict=True)
    require(root.is_dir(), "expected project directory")
    path = root / FILE
    require(path.resolve() == path, "linked policy path")
    declarations = {}
    try:
        declarations["working"] = load(path)
    except FileNotFoundError:
        pass
    changed = set(paths)
    if base:

        def git(*args):
            return subprocess.check_output(["git", "--no-replace-objects", "-C", root, *args])

        require(
            Path(git("rev-parse", "--show-toplevel").decode().rstrip("\n")).resolve() == root,
            "use the Git root for --base",
        )
        rev = git("rev-parse", "--verify", "--end-of-options", base + "^{commit}").decode().strip()
        if git("ls-tree", rev, "--", FILE):
            declarations["base"] = parse(git("show", rev + ":" + FILE))
        for data in (
            git("diff", "--no-ext-diff", "--no-renames", "--name-only", "-z", rev, "--"),
            git("diff", "--cached", "--no-renames", "--name-only", "-z", rev, "--"),
            git("ls-files", "--others", "--exclude-standard", "-z"),
        ):
            changed.update(x.decode() for x in data.split(b"\0") if x)
    plans = {k: resolve(p, sorted(changed)) for k, p in declarations.items()}
    checks = {x for p in plans.values() for x in p["checks"]}
    approval = {x for p in plans.values() for x in p["approval"]}
    known = {name for p in declarations.values() for name in p["checks"]}
    require(set(extra) <= known, "unknown task check")
    checks.update(extra)
    approval.update(reviewers)
    if FILE in changed:
        approval.add("policy-owner")
    return {
        "mode": "advisory" if plans else "legacy: retain native checks",
        "paths": sorted(changed),
        "checks": sorted(checks),
        "approval": sorted(approval),
        "plans": plans,
        "task_checks": {
            k: {n: p["checks"][n] for n in extra if n in p["checks"]} for k, p in declarations.items()
        },
        "task_approval": list(reviewers),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("paths", nargs="*")
    parser.add_argument(
        "--base", help="also include both policies and observed changes since this Git revision"
    )
    parser.add_argument(
        "--require", action="append", default=[], help="add a declared check for indirect impact"
    )
    parser.add_argument(
        "--approval", action="append", default=[], help="add a task-specific approval role"
    )
    args = parser.parse_intermixed_args()
    try:
        require(args.paths or args.base, "provide affected paths or --base")
        print(
            json.dumps(
                working_plan(args.root, args.paths, args.base, args.require, args.approval), indent=2
            )
        )
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
