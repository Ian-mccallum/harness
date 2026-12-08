"""Replay against a checkout without installing it. Also used by test_p0."""
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def invoke(scripts, name, payload, env, cursor=False):
    args = [sys.executable, str(scripts / (name + ".py"))]
    return subprocess.run(args + (["--cursor"] if cursor else []), input=json.dumps(payload),
                          capture_output=True, text=True, env=env, timeout=4)


def sandbox(folder):
    return dict(os.environ, HOME=str(folder), CLAUDE_PLUGIN_DATA=str(folder / "data"),
                HARNESS_STATE=str(folder / "state"), HARNESS_CAVE_DIR=str(folder / "absent"),
                HARNESS_DEBRIEF="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")


def fixture(root):
    root.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    (root / "Makefile").write_text('verify:\n\t@test "$$(cat value)" = good\n')


def replay(scripts, folder):
    env = sandbox(folder)
    results = {}
    for case, value, command in [
        ("positive", "good", "make verify"), ("negative", "bad", "make verify"),
        ("echo", "bad", 'printf "make verify"'), ("masked", "bad", "make verify || true"),
        ("shell_edit", "good", "make verify"), ("edit_event", "good", "make verify"),
        ("unrelated", "bad", "echo hello"), ("failure_then_echo", "bad", "make verify"),
    ]:
        root = folder / case
        fixture(root)

        def event(name, **kw):
            out = invoke(scripts, "debrief", dict(cwd=str(root), session_id=case,
                         hook_event_name=name, **kw), env)
            out.check_returncode()
            return json.loads(out.stdout or "{}")

        event("UserPromptSubmit")
        f = root / "value"
        f.write_text(value)
        for cmd in [command] + (['printf "make verify"'] if case == "failure_then_echo" else []):
            run = subprocess.run(cmd, cwd=root, shell=True, capture_output=True, env=env)
            event("PostToolUseFailure" if run.returncode else "PostToolUse",
                  tool_name="Bash", tool_input={"command": cmd})
        if case in ("shell_edit", "edit_event"):
            f.write_text("bad")
            if case == "edit_event":
                event("PostToolUse", tool_name="Edit", tool_input={"file_path": str(f)})
        msg = event("Stop")["systemMessage"]
        actual = subprocess.run(["make", "verify"], cwd=root, capture_output=True, env=env)
        results[case] = dict(final_exit=actual.returncode,
                             message=next(s for s in msg.splitlines() if s.startswith("Check")))
    return results


def measure(source, repeats=20):
    scripts = source / "plugins/harness/scripts"
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        env = sandbox(folder)
        report = {"replay": replay(scripts, folder)}
        report["malformed_exit"] = {name: invoke(scripts, name, dict(tool_name=tool,
            tool_input=["bad"]), env).returncode for name, tool in [("guard", "Bash"), ("log_skill", "Skill")]}
        root = folder / "web"
        fixture(root)
        loops = root / ".harness/loops"
        loops.mkdir(parents=True)
        (root / ".harness/profile").write_text("web")
        for count in (0, 20):
            for i in range(count):
                (loops / f"fixture-{i}.md").write_text("status: active\n")
            samples = []
            for _ in range(repeats):
                start = time.monotonic()
                p = invoke(scripts, "session_context", {"cwd": str(root)}, env)
                samples.append((time.monotonic() - start) * 1000)
                p.check_returncode()
                card = json.loads(p.stdout)["hookSpecificOutput"]["additionalContext"]
            report[f"loops_{count}"] = dict(chars=len(card), n=repeats,
                median_ms=round(statistics.median(samples), 1),
                p95_ms=round(sorted(samples)[(95*repeats-1)//100], 1), max_ms=round(max(samples), 1))
        app = folder / "native"
        app.mkdir()
        (app / "package.json").write_text('{"scripts":{"test":"node --test"}}')
        subprocess.run([sys.executable, str(scripts / "init.py"), "web", "--skills=none", str(app)],
                       capture_output=True, env=env, check=True)
        report["native"] = dict(instructions=(app / "AGENTS.md").read_text(), makefile=(app / "Makefile").exists())
        if shutil.which("npm") and shutil.which("node"):
            exits = []
            for code in (1, 0):
                (app / "test.js").write_text(f"process.exit({code})")
                result = subprocess.run(["npm", "run", "test"], cwd=app, env=env,
                                        capture_output=True, timeout=15)
                exits.append(result.returncode)
            report["native"]["npm_negative_positive"] = exits
            if exits != [1, 0]:
                raise RuntimeError(f"Unexpected native fixture exits: {exits}")
        else:
            report["native"]["npm_negative_positive"] = "unavailable"
        return report


if __name__ == "__main__":
    print(json.dumps(measure(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT), indent=2))
