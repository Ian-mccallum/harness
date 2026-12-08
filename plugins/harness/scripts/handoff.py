"""One local checkpoint history per checkout and task. Never a verification verdict."""

import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
import time
from pathlib import Path


def git(*args, check=True):
    return subprocess.run(["git", *args], capture_output=True, check=check).stdout


def fingerprint():
    digest = hashlib.sha256(git("rev-parse", "--verify", "HEAD", check=False))
    names = git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split(b"\0")
    for raw in sorted(set(names) - {b""}):
        path = Path(os.fsdecode(raw))
        if path.parent.resolve() != path.parent.absolute():
            raise ValueError(f"linked parent in checkout: {path}")
        digest.update(raw + b"\0")
        if path.is_symlink():
            value = b"link" + os.fsencode(os.readlink(path))
        elif path.is_file():
            h = hashlib.sha256()
            with path.open("rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    h.update(chunk)
            value = str(path.stat().st_mode & 0o111).encode() + h.digest()
        elif not path.exists():
            value = b"deleted"
        else:
            raise ValueError(f"unsupported nested repository or special file: {path}")
        digest.update(hashlib.sha256(value).digest())
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("show")
    sub.add_parser("history")
    save = sub.add_parser("save")
    save.add_argument("generation", type=int)
    save.add_argument(
        "state", choices=["running", "paused", "failed", "uncertain", "ready-for-review", "abandoned"]
    )
    save.add_argument("next")
    save.add_argument("--owner", required=True)
    save.add_argument("--goal")
    save.add_argument("--transfer")
    save.add_argument("--reconciled", help="how an uncertain external effect was resolved")
    save.add_argument("--note", default="")
    a = parser.parse_args()
    try:
        root = Path(os.fsdecode(git("rev-parse", "--show-toplevel")).rstrip("\n")).resolve()
        os.chdir(root)
        os.umask(0o077)
        folder = (
            Path(os.getenv("HARNESS_STATE", Path.home() / ".local/state/harness")).expanduser().resolve()
        )
        if folder == root or root in folder.parents:
            raise ValueError("keep task state outside the checkout")
        folder.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(folder / "handoffs.sqlite3") as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS steps(repo TEXT, task TEXT, generation INTEGER, body TEXT, PRIMARY KEY(repo,task,generation))"
            )
            key = (str(root), a.task)
            rows = [
                json.loads(r[0])
                for r in db.execute(
                    "SELECT body FROM steps WHERE repo=? AND task=? ORDER BY generation", key
                )
            ]
            old = rows[-1] if rows else {}
            if a.action == "history":
                result = rows
            elif a.action == "show":
                if not old:
                    raise ValueError("unknown task")
                result = dict(
                    old,
                    stale=old["source"] != fingerprint(),
                    resume="reconcile pending effects and inspect current inputs before retrying",
                )
            else:
                if a.generation != len(rows) or old.get("owner", a.owner) != a.owner:
                    raise ValueError("stale generation or different owner, inspect show")
                if (
                    old.get("state") == "uncertain"
                    and a.state != "uncertain"
                    and not (a.reconciled or "").strip()
                ):
                    raise ValueError("record --reconciled evidence before leaving uncertain state")
                goal = a.goal or old.get("goal")
                if not all(x and x.strip() for x in (goal, a.owner, a.next, a.transfer or a.owner)):
                    raise ValueError("provide goal, owner and next action")
                result = {
                    "task": a.task,
                    "generation": len(rows) + 1,
                    "owner": a.transfer or a.owner,
                    "recorded_by": a.owner,
                    "reconciled": a.reconciled,
                    "goal": goal,
                    "state": a.state,
                    "next": a.next,
                    "note": a.note,
                    "source": fingerprint(),
                    "timestamp": time.time(),
                }
                # Concurrent writers of the same next generation cannot both insert.
                db.execute(
                    "INSERT INTO steps VALUES(?,?,?,?)", (*key, len(rows) + 1, json.dumps(result))
                )
        print(json.dumps(result, indent=2))
    except (OSError, sqlite3.Error, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
