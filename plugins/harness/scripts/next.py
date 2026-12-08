#!/usr/bin/env python3
"""The /next queue: .harness/next.md, one markdown checklist item per line.

Every change goes through this script, so the model never rewrites the file and
cannot drop items. Order is priority. At most one item is in progress.

  - [~] Stop-hook verifier · done: `make verify` + test_stop_verifier · ~45m
  - [ ] Ponytail A/B · done: 10 runs scored · ~1h · needs: Ian
  - [x] Plan doc · 2026-11-18

Usage: next.py [--repo PATH] list | pick | check
                              add "<task>" --done "<check>" [--size 45m] [--needs Ian]
                              start [N] | done [N]          (N is the 1-based item number from list)
"""
import datetime
import re
import sys
from pathlib import Path

ITEM = re.compile(r"^- \[([ ~x])\] (\S.*)$")
HEADER = "# Next\n"


def path_for(repo):
    return Path(repo) / ".harness" / "next.md"


def load(repo):
    path = path_for(repo)
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else HEADER.splitlines()
    return path, lines


def items(lines):
    """[(line index, state, title, {field: value})]"""
    found = []
    for i, line in enumerate(lines):
        match = ITEM.match(line)
        if not match:
            continue
        parts = match.group(2).split(" · ")
        fields = {}
        for part in parts[1:]:
            key, sep, value = part.partition(": ")
            if sep:
                fields[key.strip()] = value.strip()
            elif part.startswith("~"):
                fields["size"] = part[1:]
            else:
                fields["date"] = part
        found.append((i, match.group(1), parts[0], fields))
    return found


def problems(lines):
    errors, active = [], 0
    for n, line in enumerate(lines, 1):
        if not line.strip() or line.startswith("#"):
            continue
        if not ITEM.match(line):
            errors.append(f"line {n}: not a queue item: {line[:60]}")
    for i, state, title, fields in items(lines):
        active += state == "~"
        if state != "x" and not fields.get("done"):
            errors.append(f"line {i + 1}: '{title}' has no `done:` check")
    if active > 1:
        errors.append(f"{active} items in progress; the limit is one")
    return errors


def render(i, number, state, title, fields):
    extra = " · ".join(f"{k}: {v}" for k, v in fields.items() if k in ("done", "needs"))
    size = f" · ~{fields['size']}" if fields.get("size") else ""
    return f"{number}. [{state}] {title}" + (f" · {extra}" if extra else "") + size


def pick(lines):
    """The item /next should take: the one in progress, else the first open item that does not need Ian."""
    open_items = [it for it in items(lines) if it[1] != "x"]
    return next((it for it in open_items if it[1] == "~"), None) or \
        next((it for it in open_items if "needs" not in it[3]), None)


def save(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def set_state(lines, number, state):
    found = items(lines)
    if number is None:
        target = pick(lines) if state == "~" else next((it for it in found if it[1] == "~"), None)
    else:
        target = found[number - 1] if 0 < number <= len(found) else None
    if target is None:
        raise SystemExit("No such item. Run `next.py list`.")
    if state == "~":
        for i, current, _, _ in found:
            if current == "~" and i != target[0]:
                raise SystemExit("Another item is in progress. Finish it with `next.py done` first (WIP limit is one).")
    i, _, title, fields = target
    line = f"- [{state}] {lines[i][6:]}"
    if state == "x":
        line = f"- [x] {title} · {datetime.date.today().isoformat()}"
    lines[i] = line
    return title


def main(argv):
    repo = "."
    if "--repo" in argv:
        at = argv.index("--repo")
        repo, argv = argv[at + 1], argv[:at] + argv[at + 2:]
    command = argv[0] if argv else "list"
    path, lines = load(repo)

    if command == "list":
        found = items(lines)
        if not found:
            print("Queue is empty. Add one: next.py add \"<task>\" --done \"<check>\"")
            return 0
        done = sum(1 for it in found if it[1] == "x")
        print(f"Queue {done}/{len(found)} done")
        for n, (i, state, title, fields) in enumerate(found, 1):
            print(render(i, n, state, title, fields))
        return 0
    if command == "pick":
        target = pick(lines)
        if target is None:
            print("Nothing to pick: the queue is empty, done, or only has items that need Ian.")
            return 1
        number = [it[0] for it in items(lines)].index(target[0]) + 1
        print(render(*target[:1], number, *target[1:]))
        return 0
    if command == "check":
        errors = problems(lines)
        print("\n".join(errors) if errors else "ok")
        return 1 if errors else 0
    if command == "add":
        args = argv[1:]
        options = {}
        for flag in ("--done", "--size", "--needs"):
            if flag in args:
                at = args.index(flag)
                options[flag[2:]] = args[at + 1]
                args = args[:at] + args[at + 2:]
        task = " ".join(args).strip().replace(" · ", " - ")
        if not task or not options.get("done"):
            print("Every item needs a task and a check: next.py add \"<task>\" --done \"<check>\"")
            return 1
        line = f"- [ ] {task} · done: {options['done']}"
        if options.get("size"):
            line += f" · ~{options['size'].lstrip('~')}"
        if options.get("needs"):
            line += f" · needs: {options['needs']}"
        save(path, lines + [line])
        print(f"Added: {task}")
        return 0
    if command in ("start", "done"):
        number = int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else None
        title = set_state(lines, number, "~" if command == "start" else "x")
        save(path, lines)
        print(f"{'Started' if command == 'start' else 'Done'}: {title}")
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
