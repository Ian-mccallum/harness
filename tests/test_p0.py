import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from p0_probe import ROOT, fixture, invoke, replay, sandbox

S = ROOT / "plugins/harness/scripts"


class Controls(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.root = self.home / "project with spaces"
        self.env = sandbox(self.home)

    def hook(self, name, payload, cursor=False):
        p = invoke(S, name, {"cwd": str(self.root), **payload}, self.env, cursor)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout or "{}")

    def init(self, *args, ok=True):
        p = subprocess.run([sys.executable, str(S / "init.py"), *args, str(self.root)],
                           text=True, capture_output=True, env=self.env)
        self.assertEqual(p.returncode == 0, ok, p.stderr)
        return p.stdout + p.stderr

    def test_debrief_never_certifies_shell_text(self):
        rows = replay(S, self.home)
        for case, row in rows.items():
            with self.subTest(case=case):
                self.assertEqual(row["final_exit"] == 0, case == "positive")
                self.assertNotRegex(row["message"], "✓|passed")
                self.assertIn("unverified", row["message"].lower())
        for case in ("negative", "failure_then_echo"):
            self.assertIn("failure", rows[case]["message"])
        self.assertIn("stale", rows["edit_event"]["message"])

    def test_malformed_hooks_and_valid_denial(self):
        fixture(self.root)
        for bad in (None, [1], 3, "x", {"command": [1]}, {"command": None}):
            with self.subTest(bad=bad):
                self.hook("guard", dict(tool_name="Bash", tool_input=bad))
                self.hook("log_skill", dict(tool_name="Skill", tool_input=bad))
                self.hook("guard", {"command": bad}, True)
        self.hook("session_context", {"cwd": []})
        self.hook("session_context", {"cwd": "a\0b"})
        self.assertEqual(self.hook("guard", {"command": "git reset --hard"}, True)["permission"], "deny")
        self.assertEqual(self.hook("guard", {"command": "git status"}, True)["permission"], "allow")

    def test_card_overflow_and_partial_metadata(self):
        fixture(self.root)
        folder = self.root / ".harness/loops"
        folder.mkdir(parents=True)
        for i in range(40):
            (folder / ("long-name-" * 12 + str(i) + ".md")).write_text("status: active")
        (self.root / ".harness/rules.md").touch()
        (self.root / "package.json").write_text('{"scripts":[]}')
        for cursor in (False, True):
            start = time.monotonic()
            out = self.hook("session_context", {}, cursor)
            self.assertLess(time.monotonic()-start, 1)
            card = out["additional_context"] if cursor else out["hookSpecificOutput"]["additionalContext"]
            self.assertLessEqual(len(card), 900)
            for text in ("40", ".harness/loops", "rules.md", "make verify", "review", "Try next", "Handoff", "approval"):
                self.assertIn(text, card)

    def test_slow_git_and_unknown_status(self):
        fixture(self.root)
        git = self.home / "git"
        git.write_text('#!/bin/sh\ncase "$*" in *status*) exec sleep 2;; esac\nexec "' + shutil.which("git") + '" "$@"\n')
        git.chmod(0o755)
        self.env["PATH"] = str(self.home) + os.pathsep + self.env["PATH"]
        start = time.monotonic()
        card = self.hook("session_context", {})["hookSpecificOutput"]["additionalContext"]
        self.assertLess(time.monotonic()-start, 1)
        self.assertIn("unknown", card)
        self.assertNotIn("0 uncommitted", card)
        self.assertEqual(self.hook("guard", {"command": "git reset --hard"}, True)["permission"], "deny")
        self.assertEqual(self.hook("guard", {"command": "git status"}, True)["permission"], "allow")

    def test_preview_and_partial_preservation(self):
        self.init("python", "--preview")
        self.assertFalse(self.root.exists())
        fixture(self.root)
        (self.root / "AGENTS.md").write_text("KEEP")
        (self.root / "Makefile").write_text("local:\n\ttrue\n")
        before = self.snapshot()
        preview = self.init("python", "--preview")
        self.assertIn("AGENTS.md", preview)
        self.assertIn("missing", preview.lower())
        self.assertEqual(before, self.snapshot())
        self.init("python", "--skills=none")
        self.assertEqual((self.root / "AGENTS.md").read_text(), "KEEP")
        self.assertIn("conflict", self.init("web", "--skills=none", ok=False).lower())
        self.assertEqual((self.root / ".harness/profile").read_text().strip(), "python")

    def snapshot(self):
        return {str(p):p.read_bytes() for p in self.root.rglob("*") if p.is_file() and ".git" not in p.parts}

    def test_native_command_and_repeat(self):
        self.root.mkdir()
        (self.root / "package.json").write_text('{"scripts":{"build":"echo build","test":"node test.js"}}')
        script = self.root / "test.js"
        script.write_text("process.exit(1)")
        before = self.snapshot()
        self.assertIn("npm run test", self.init("--preview", "--skills=none"))
        self.assertEqual(before, self.snapshot())
        self.init("--skills=none")
        text = (self.root / "AGENTS.md").read_text()
        self.assertIn("npm run test", text)
        self.assertNotIn("make verify", text)
        self.assertFalse((self.root / "Makefile").exists())
        before = self.snapshot()
        self.init("--skills=none")
        self.assertEqual(before, self.snapshot())

    def test_no_invented_target_and_nested_npm(self):
        fixture(self.root)
        (self.root / "Makefile").write_text("other:\n\ttrue\n")
        (self.root / "package.json").write_text("null")
        self.init("python", "--skills=none")
        self.assertNotIn("make verify", (self.root / "AGENTS.md").read_text())
        child = self.root / "web app"
        child.mkdir()
        (child / "package.json").write_text('{"scripts":{"test:unit":"node test.js"}}')
        self.assertIn("npm --prefix 'web app' run test:unit", self.init("--preview"))

    def test_empty_suite_fails(self):
        (self.home / "tests").mkdir()
        shutil.copy(ROOT / "Makefile", self.home)
        for f in (ROOT / "tests").glob("run*.py"):
            shutil.copy(f, self.home / "tests")
        p = subprocess.run(["make", "test"], cwd=self.home, capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("no tests", (p.stdout+p.stderr).lower())

    def test_guard_uses_selected_git_tree_and_handles_bad_home(self):
        fixture(self.root)
        clean = self.home / "clean"
        clean.mkdir()
        subprocess.run(["git", "init", "-q", str(clean)], check=True)
        for target, expected in ((self.root, "deny"), (clean, "allow")):
            result = self.hook("guard", {"cwd":str(clean), "command":f"git -C '{target}' reset --hard"}, True)
            self.assertEqual(result["permission"], expected)
        out = self.hook("guard", {"command":"rm -r ~no_such_harness_user_12345 /"}, True)
        self.assertEqual(out["permission"], "deny")

    def test_external_skill_links_rejected_before_writes(self):
        self.root.mkdir()
        outside = self.home / "other"
        outside.mkdir()
        (self.root / ".agents").symlink_to(outside, target_is_directory=True)
        for args in (["--preview"], []):
            self.init("python", "--skills=plan", *args, ok=False)
            self.assertFalse((self.root / ".git").exists())
            self.assertEqual(list(outside.iterdir()), [])
        (self.root / ".harness").mkdir()
        (self.root / ".harness/profile").write_text("python")
        self.init("skills", "--skills=plan", ok=False)
        self.assertEqual(list(outside.iterdir()), [])

    def test_long_card_and_deadline(self):
        fixture(self.root)
        package = self.home / ("a" * (155 - len(str(self.home))))
        shutil.copytree(S, package / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        (package / "WORKFLOW.md").touch()
        self.root = self.root.rename(self.home / ("b"*80))
        loops = self.root / ".harness/loops"
        loops.mkdir(parents=True)
        (loops / "a.md").write_text("status: active")
        (self.root / ".harness/rules.md").touch()
        (self.root / ".harness/profile").write_text("enterprise")
        registry = Path(self.env["HARNESS_CAVE_DIR"]) / "registry/projects.json"
        registry.parent.mkdir(parents=True)
        registry.write_text(json.dumps({"projects":[dict(path=str(self.root),id="c"*500,group="d"*500)]}))
        p = invoke(package / "scripts", "session_context", dict(cwd=str(self.root)), self.env)
        card = json.loads(p.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertLessEqual(len(card), 900)
        self.assertIn("approval",card)
        git = self.home / "git"
        git.write_text("#!/bin/sh\nexec sleep 3\n")
        git.chmod(0o755)
        self.env["PATH"] = str(self.home) + os.pathsep + self.env["PATH"]
        start = time.monotonic()
        self.hook("session_context", {})
        self.assertLess(time.monotonic()-start,1)

    def test_empty_failed_skipped_and_passing_inventory(self):
        tests = self.home / "tests"
        tests.mkdir()
        shutil.copy(ROOT / "Makefile", self.home)
        shutil.copy(ROOT / "tests/run_suite.py", tests)
        for body, ok in [("self.fail()", False), ("self.skipTest('missing')", False), ("self.assertTrue(True)", True)]:
            (tests / "test_example.py").write_text("import unittest\nclass Case(unittest.TestCase):\n    def test_one(self): "+body+"\n")
            p = subprocess.run(["make", "test"], cwd=self.home, capture_output=True, text=True)
            self.assertEqual(p.returncode == 0, ok, p.stderr)

    def test_missing_nested_folder_inherits_git(self):
        fixture(self.root)
        self.root = self.root / "new"
        self.init("python", "--skills=none")
        self.assertFalse((self.root / ".git").exists())
        self.assertTrue((self.root / "AGENTS.md").exists())

    def test_failure_payload_and_legacy_records_stay_unverified(self):
        fixture(self.root)
        sid = "old"
        ctx = dict(session_id=sid, hook_event_name="UserPromptSubmit")
        self.hook("debrief", ctx)
        with (self.home / "data/ledger/old.jsonl").open("a") as f:
            f.write(json.dumps(dict(k="check", ts=time.time(), ok=True, cmd="make verify"))+"\n")
        ctx.update(hook_event_name="PostToolUse", tool_name="Bash", tool_input={"command":"make verify"},
                   tool_response={"exit_code":1})
        self.hook("debrief", ctx)
        ctx.update(hook_event_name="Stop")
        text = self.hook("debrief",ctx)["systemMessage"]
        self.assertIn("unverified",text)
        self.assertIn("1 tool failure",text)
        self.assertNotIn("passed",text)

    def test_guard_explicit_tree_and_timeout(self):
        fixture(self.root)
        for cmd, expected in (("git --work-tree=. status","allow"),("git --work-tree=. reset --hard","deny")):
            self.assertEqual(self.hook("guard", {"command":cmd}, True)["permission"],expected)
        git = self.home / "git"
        git.write_text("#!/bin/sh\nexec sleep 3\n")
        git.chmod(0o755)
        self.env["PATH"] = str(self.home) + os.pathsep + self.env["PATH"]
        start = time.monotonic()
        self.assertEqual(self.hook("guard", {"command":"git push --force"}, True)["permission"],"deny")
        self.assertLess(time.monotonic()-start,1)

    def test_stale_existing_instruction_warns_without_rewriting(self):
        self.root.mkdir()
        (self.root / "package.json").write_text('{"scripts":{"test":"node test.js"}}')
        (self.root / "AGENTS.md").write_text("Run make verify")
        text = self.init("--preview")
        self.assertIn("make verify was not detected", text)
        self.assertEqual((self.root / "AGENTS.md").read_text(),"Run make verify")
