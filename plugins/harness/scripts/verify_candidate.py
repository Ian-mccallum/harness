"""Run from a trusted installation and account on an owner-controlled Git mirror.
Only the direct exit and owner-held report are authoritative. Never ingest a worker verdict.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import policy
from policy import require

DEFAULTS = [
    ".harness/**",
    ".github/**",
    "**/Makefile",
    "**/tests/**",
    "**/test/**",
    "**/fixtures/**",
    "**/goldens/**",
    "**/__snapshots__/**",
    "**/test_*",
    "**/*_test.*",
    "**/*.test.*",
    "**/*.spec.*",
    "**/*.snap",
    "**/package.json",
    "**/pyproject.toml",
    "**/pytest.ini",
]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(repo, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", repo, *args], timeout=60)


def tree(repo, rev):
    require(
        isinstance(rev, str) and re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", rev),
        "expected full commit ID",
    )
    require(
        git(repo, "rev-parse", "--verify", rev + "^{commit}").decode().strip() == rev,
        "expected canonical full commit ID",
    )
    entries = {}
    for row in git(repo, "ls-tree", "-rz", rev).split(b"\0"):
        if not row:
            continue
        meta, raw = row.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        name = raw.decode()
        policy.relative(name)
        require(
            mode in ("100644", "100755") and kind == "blob" and ".git" not in name.lower().split("/"),
            f"unsupported link, submodule or reserved path: {name}",
        )
        require(name not in entries, f"duplicate tree path: {name}")
        entries[name] = (mode, oid)
    return entries


def extract(repo, entries, folder):
    # Read literal blobs. Archive attributes and checkout filters cannot hide or transform inputs.
    for name, (mode, oid) in entries.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as out:
            out.write(git(repo, "cat-file", "blob", oid))
        path.chmod(int(mode, 8))


def evaluate(repo, rev, owner, report):
    raw = (owner / "contract.json").read_bytes()
    grader = (owner / "grade.py").read_bytes()
    report.update(
        contract=digest(raw),
        grader=digest(grader),
        runner=digest(Path(__file__).read_bytes()),
        resolver=digest(Path(policy.__file__).read_bytes()),
    )
    spec = json.loads(raw, object_pairs_hook=policy.unique)
    require(
        isinstance(spec, dict) and set(spec) <= {"base", "cases", "required", "protect", "review"},
        "unknown contract field",
    )
    required, cases, patterns = spec["required"], spec["cases"], spec["protect"]
    require(
        policy.strings(required) and required and isinstance(cases, dict) and policy.strings(patterns),
        "need mandatory checks, expected cases and protected paths",
    )
    for pattern in patterns:
        policy.relative(pattern, True)
    base = spec["base"]
    before, after = tree(repo, base), tree(repo, rev)
    git(repo, "fsck", "--strict", "--no-reflogs", "--no-dangling", base, rev)
    git(repo, "merge-base", "--is-ancestor", base, rev)
    paths = sorted(p for p in before.keys() | after.keys() if before.get(p) != after.get(p))
    protected = [p for p in paths if any(policy.matches(g, p) for g in DEFAULTS + patterns)]
    report.update(base=base, changed=paths, protected_changes=protected, plans={})
    if protected:
        review = spec.get("review", {})
        require(
            isinstance(review, dict)
            and review.get("commit") == rev
            and policy.strings([review.get("owner"), review.get("reason")]),
            "protected changes require owner disposition for this commit",
        )
        report["review"] = review
    checks = set(required)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for label, entries in [("base", before), ("candidate", after)]:
            if policy.FILE in entries:
                data = git(repo, "cat-file", "blob", entries[policy.FILE][1])
                path = work / label
                path.write_bytes(data)
                plan = policy.resolve(policy.load(path), paths)
                report["plans"][label] = plan
                checks.update(plan["checks"])
        expected = {}
        for key in sorted(checks):
            ids = cases.get(key)
            require(
                policy.strings(ids) and ids and len(set(ids)) == len(ids),
                f"missing or invalid inventory: {key}",
            )
            expected[key] = dict.fromkeys(ids, True)
        report["expected"] = expected
        snapshot = work / "source"
        snapshot.mkdir()
        extract(repo, after, snapshot)
        script = work / "grade.py"
        script.write_bytes(grader)
        # The trusted adapter inspects data or invokes a separately isolated runner.
        # Never import or run candidate code with the authority of this process.
        run = subprocess.run(
            [sys.executable, "-I", script, snapshot],
            cwd=work,
            input=json.dumps(sorted(checks)).encode(),
            capture_output=True,
            check=False,
            timeout=120,
        )
        report.update(
            exit=run.returncode, stdout_sha256=digest(run.stdout), stderr_sha256=digest(run.stderr)
        )
        require(run.returncode == 0, "grader execution failed")
        actual = json.loads(run.stdout, object_pairs_hook=policy.unique)
        report["observed"] = actual
        require(
            json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True),
            "failed, missing, extra or invalid case results",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mirror", type=Path)
    parser.add_argument("commit")
    parser.add_argument("authority", type=Path)
    args = parser.parse_args()
    repo, owner = args.mirror.resolve(), args.authority.resolve()
    if owner == repo or repo in owner.parents:
        parser.error("authority must be separate from source")
    os.umask(0o077)
    report = {
        "commit": args.commit,
        "passed": False,
        "scope": "specified deterministic cases only",
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "attempt": uuid.uuid4().hex,
    }
    try:
        evaluate(repo, args.commit, owner, report)
        report["passed"] = True
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        report["error"] = str(exc)
    folder = owner / "runs"
    folder.mkdir(exist_ok=True)
    output = json.dumps(report, indent=2, allow_nan=False)
    with (folder / (report["attempt"] + ".json")).open("x") as f:
        f.write(output + "\n")
    print(output)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
