#!/usr/bin/env python3
"""Statusline tap: save plan-limit usage and context % where the debrief hook can read them.

Hooks never receive `rate_limits`; only the statusline does. Pipe the statusline
input through this script (it prints nothing) and keep your own statusline as is:

  input=$(cat); printf '%s' "$input" | python3 ~/Coding/harness/plugins/harness/scripts/statusline_tap.py; ...
"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import state_dir  # noqa: E402


def write(path, data):
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    tmp.replace(path)


def main():
    try:
        payload = json.load(sys.stdin)
        folder = state_dir()
        limits = payload.get("rate_limits")
        if isinstance(limits, dict) and limits:
            write(folder / "limits.json", limits)
        session = payload.get("session_id")
        used = (payload.get("context_window") or {}).get("used_percentage")
        if isinstance(session, str) and isinstance(used, (int, float)):
            (folder / "context").mkdir(exist_ok=True)
            write(folder / "context" / (re.sub(r"[^\w-]", "_", session) + ".json"), {"used_percentage": used})
    except Exception:  # noqa: BLE001  never break the statusline
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
