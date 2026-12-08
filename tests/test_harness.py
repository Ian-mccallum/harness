"""Both sides of every rule: it fires when it should and stays quiet when it shouldn't."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins" / "harness" / "scripts"
DATA = tempfile.mkdtemp()
os.environ["CLAUDE_PLUGIN_DATA"] = DATA


def run(script, payload, **env):
    out = subprocess.run([sys.executable, str(SCRIPTS / script)], input=json.dumps(payload), capture_output=True,
                         text=True, env={**os.environ, **env}, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout) if out.stdout.strip() else None


def make_repo(dirty):
    root = Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / "a.txt").write_text("one")
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"], check=True)
    if dirty:
        (root / "a.txt").write_text("uncommitted")
    return root


def guard(command, cwd):
    result = run("guard.py", {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)})
    return result["hookSpecificOutput"]["permissionDecision"] if result else "allow"


class GuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dirty, cls.clean = make_repo(True), make_repo(False)

    def test_blocks_discards_in_dirty_tree(self):
        for command in ("git reset --hard", "git clean -fd", "git checkout .", "git checkout -- .",
                        "git restore .", "git stash drop", "cd x && git reset --hard HEAD~1", "git -C . reset --hard"):
            with self.subTest(command):
                self.assertEqual(guard(command, self.dirty), "deny")

    def test_allows_discards_in_clean_tree(self):
        for command in ("git reset --hard", "git clean -fd", "git checkout ."):
            with self.subTest(command):
                self.assertEqual(guard(command, self.clean), "allow")

    def test_allows_safe_git_in_dirty_tree(self):
        for command in ("git status", "git reset --soft HEAD~1", "git checkout -b feature", "git checkout -- a.txt",
                        "git restore --staged .", "git stash push -u -m save", "git clean -n", "git push --force-with-lease"):
            with self.subTest(command):
                self.assertEqual(guard(command, self.dirty), "allow")

    def test_force_push(self):
        self.assertEqual(guard("git push --force origin main", self.clean), "deny")
        self.assertEqual(guard("git push -f", self.clean), "deny")
        self.assertEqual(guard("git push origin +main", self.clean), "deny")
        self.assertEqual(guard("git push origin main", self.clean), "allow")
        self.assertEqual(guard("git push --force-with-lease origin main", self.clean), "allow")

    def test_recursive_delete(self):
        for command in ("rm -rf /", "rm -rf ~", "rm -rf $HOME", "rm -rf .", "rm -rf *", f"rm -rf {self.clean}"):
            with self.subTest(command):
                self.assertEqual(guard(command, self.clean), "deny")
        for command in ("rm -rf node_modules", "rm -rf build/", "rm a.txt", "rm -f a.txt"):
            with self.subTest(command):
                self.assertEqual(guard(command, self.clean), "allow")

    def test_ignores_other_tools(self):
        self.assertIsNone(run("guard.py", {"tool_name": "Edit", "tool_input": {}, "cwd": str(self.dirty)}))

    def test_denial_is_logged(self):
        guard("git reset --hard", self.dirty)
        events = [json.loads(l) for l in (Path(DATA) / "events.jsonl").read_text().splitlines()]
        self.assertTrue(any(e["kind"] == "guard" and "reset --hard" in e["command"] for e in events))


class SessionContextTest(unittest.TestCase):
    def test_card_in_repo(self):
        root = make_repo(True)
        (root / "Makefile").write_text("verify:\n\ttrue\n")
        text = run("session_context.py", {"cwd": str(root)})["hookSpecificOutput"]["additionalContext"]
        self.assertIn("2 uncommitted", text)  # modified a.txt + untracked Makefile
        self.assertIn("make verify", text)
        self.assertIn("Profile:", text)
        self.assertIn("Try next", text)
        self.assertIn("Handoff", text)
        self.assertLess(len(text), 1100)

    def test_silent_outside_repo(self):
        self.assertIsNone(run("session_context.py", {"cwd": tempfile.mkdtemp()}))

    def test_missing_verify_is_flagged(self):
        text = run("session_context.py", {"cwd": str(make_repo(False))})["hookSpecificOutput"]["additionalContext"]
        self.assertIn("No verify command", text)


class AuditTest(unittest.TestCase):
    def test_scores_and_gaps(self):
        root = make_repo(False)
        out = subprocess.run([sys.executable, str(SCRIPTS / "audit.py"), str(root), "--json"], capture_output=True, text=True)
        result = json.loads(out.stdout)
        gaps = {c["name"] for c in result["checks"] if not c["ok"]}
        self.assertIn("verify command", gaps)
        self.assertIn("instruction file", gaps)
        self.assertIn("profile known", gaps)
        (root / "AGENTS.md").write_text("# Agents\n")
        (root / "CLAUDE.md").write_text("@AGENTS.md\n")
        result = json.loads(subprocess.run([sys.executable, str(SCRIPTS / "audit.py"), str(root), "--json"],
                                           capture_output=True, text=True).stdout)
        self.assertNotIn("instruction file", {c["name"] for c in result["checks"] if not c["ok"]})


class ProfileTest(unittest.TestCase):
    def classify(self, root):
        sys.path.insert(0, str(SCRIPTS))
        import profiles
        return profiles.classify(root)

    def test_shapes(self):
        web = make_repo(False)
        (web / "package.json").write_text("{}")
        self.assertEqual(self.classify(web)["name"], "web")

        python = make_repo(False)
        (python / "pyproject.toml").write_text("[project]\nname='x'\n")
        self.assertEqual(self.classify(python)["name"], "python")

        mixed = make_repo(False)
        (mixed / "package.json").write_text("{}")
        (mixed / "pyproject.toml").write_text("[project]\nname='x'\n")
        self.assertEqual(self.classify(mixed)["name"], "mixed")

        nested = make_repo(False)
        (nested / "pyproject.toml").write_text("[project]\nname='x'\n")
        (nested / "dashboard").mkdir()
        (nested / "dashboard" / "package.json").write_text("{}")
        self.assertEqual(self.classify(nested)["name"], "mixed")

    def test_tenant_intent_beats_stack_and_readme_does_not(self):
        site = make_repo(False)
        (site / "package.json").write_text("{}")
        (site / "README.md").write_text("A multi-tenant platform for everyone.")
        self.assertEqual(self.classify(site)["name"], "web")
        (site / "PRODUCT.md").write_text("Each request is scoped by tenant_id.")
        found = self.classify(site)
        self.assertEqual(found["name"], "enterprise")
        self.assertEqual(found["source"], "detected")

    def test_declaration_wins(self):
        root = make_repo(False)
        (root / "PRODUCT.md").write_text("tenant_id isolates every row.")
        (root / ".harness").mkdir()
        (root / ".harness" / "profile").write_text("web\n")
        found = self.classify(root)
        self.assertEqual((found["name"], found["source"]), ("web", "declared"))

    def test_filename_signal(self):
        root = make_repo(False)
        (root / "src").mkdir()
        (root / "src" / "tenant_scope.py").write_text("x = 1\n")
        self.assertEqual(self.classify(root)["name"], "enterprise")


class InitTest(unittest.TestCase):
    def run_init(self, root, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / "init.py"), *args, str(root)],
                              capture_output=True, text=True)

    def test_empty_folder_needs_a_word(self):
        root = Path(tempfile.mkdtemp())
        out = self.run_init(root)
        self.assertEqual(out.returncode, 2)
        self.assertFalse((root / ".harness").exists())
        self.assertIn("web", out.stderr)

    def test_new_python_project(self):
        root = Path(tempfile.mkdtemp())
        out = self.run_init(root, "python")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual((root / ".harness" / "profile").read_text().strip(), "python")
        self.assertIn("@AGENTS.md", (root / "CLAUDE.md").read_text())
        self.assertIn("\tpython3 -m pytest", (root / "Makefile").read_text())
        self.assertIn(".env", (root / ".gitignore").read_text())
        self.assertTrue((root / ".git").exists())
        before = {path: path.read_bytes() for path in root.rglob("*") if path.is_file() and ".git" not in path.parts}
        again = self.run_init(root, "python")
        self.assertEqual(again.returncode, 0, again.stderr)
        after = {path: path.read_bytes() for path in root.rglob("*") if path.is_file() and ".git" not in path.parts}
        self.assertEqual(before, after)

    def test_existing_instructions_stay(self):
        root = make_repo(False)
        (root / "AGENTS.md").write_text("KEEP\n")
        (root / ".gitignore").write_text("node_modules\n")
        out = self.run_init(root, "enterprise")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual((root / "AGENTS.md").read_text(), "KEEP\n")
        self.assertFalse((root / "PRODUCT.md").exists())
        self.assertIn("node_modules", (root / ".gitignore").read_text())
        self.assertIn(".env.*", (root / ".gitignore").read_text())
        self.assertEqual((root / ".harness" / "profile").read_text().strip(), "enterprise")

    def test_detects_web_without_a_word(self):
        root = make_repo(False)
        (root / "package.json").write_text("{}\n")
        out = self.run_init(root)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual((root / ".harness" / "profile").read_text().strip(), "web")
        self.assertIn("npm test", (root / "Makefile").read_text())



class SkillTemplateTest(unittest.TestCase):
    TEMPLATES = SCRIPTS.parent / "templates" / "skills"

    def run_init(self, root, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / "init.py"), *args, str(root)],
                              capture_output=True, text=True)

    def skill(self, root, name):
        return (root / ".claude" / "skills" / name / "SKILL.md").read_text()

    def test_templates_carry_no_other_project(self):
        import re
        sys.path.insert(0, str(SCRIPTS))
        import skills
        known = {"project", "stack", "ui_dir", "docs_dir", "verify", "test_cmd", *skills.FIELDS.values()}
        for path in self.TEMPLATES.glob("*/SKILL.md"):
            text = path.read_text()
            for word in ("Synova", "videograph", "grandpa"):
                self.assertNotIn(word.lower(), text.lower(), f"{path.parent.name} mentions {word}")
            self.assertLessEqual(set(re.findall(r"\{\{(\w+)\}\}", text)), known, path.parent.name)
            self.assertLessEqual(set(re.findall(r"\{\{#(\w+)\}\}", text)), {"web", "python", "enterprise"})
        self.assertEqual({p.parent.name for p in self.TEMPLATES.glob("*/SKILL.md")}, set(skills.CORE + skills.WEB))

    def test_web_repo_gets_filled_ui_skills(self):
        root = Path(tempfile.mkdtemp()) / "shop"
        root.mkdir()
        (root / "package.json").write_text('{"dependencies": {"react": "1"}, "scripts": {"test": "vitest"}}')
        out = self.run_init(root, "web")
        self.assertEqual(out.returncode, 0, out.stderr)
        ui = self.skill(root, "skill-ui")
        self.assertIn("for shop,", ui)
        self.assertIn("React", ui)
        self.assertNotIn("{{", ui)
        tests = self.skill(root, "write-tests")
        self.assertIn("userEvent", tests)
        self.assertNotIn("pytest.raises", tests)
        self.assertIn("What it is", out.stdout)

    def test_python_repo_skips_ui_skills(self):
        root = Path(tempfile.mkdtemp())
        out = self.run_init(root, "python")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertFalse((root / ".claude" / "skills" / "skill-ui").exists())
        tests = self.skill(root, "write-tests")
        self.assertIn("pytest.raises", tests)
        self.assertNotIn("userEvent", tests)

    def test_answers_fill_blanks_and_keep_edits(self):
        root = Path(tempfile.mkdtemp())
        self.run_init(root, "web")
        path = root / ".claude" / "skills" / "skill-ui" / "SKILL.md"
        path.write_text(path.read_text() + "MY RULE\n")
        (root / "PRODUCT.md").write_text("# Product\n\nWhat it is: A bakery site.\n\nWho it is for:\n- Locals\n")
        out = self.run_init(root, "skills")
        self.assertEqual(out.returncode, 0, out.stderr)
        ui = path.read_text()
        self.assertIn("| Product | A bakery site. |", ui)
        self.assertIn("| For | Locals |", ui)
        self.assertIn("[fill in: Main event in PRODUCT.md]", ui)
        self.assertIn("MY RULE", ui)
        self.assertIn("Main event", out.stdout)

    def test_existing_skill_is_never_replaced(self):
        root = make_repo(False)
        (root / ".claude" / "skills" / "plan").mkdir(parents=True)
        (root / ".claude" / "skills" / "plan" / "SKILL.md").write_text("MINE\n")
        out = self.run_init(root, "python")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(self.skill(root, "plan"), "MINE\n")
        self.assertIn("left as they are: plan", out.stdout)

    def test_skill_choice(self):
        root = Path(tempfile.mkdtemp())
        self.run_init(root, "web", "--skills=none")
        self.assertFalse((root / ".claude").exists())
        other = Path(tempfile.mkdtemp())
        self.run_init(other, "python", "--skills=skill-ui")
        self.assertEqual([p.name for p in (other / ".claude" / "skills").iterdir()], ["skill-ui"])


def guard_cursor(command, cwd):
    out = subprocess.run([sys.executable, str(SCRIPTS / "guard.py"), "--cursor"], capture_output=True, text=True,
                         input=json.dumps({"command": command, "cwd": str(cwd), "hook_event_name": "beforeShellExecution"}),
                         timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)["permission"]


class OtherAgentsTest(unittest.TestCase):
    def test_cursor_guard_blocks_discard_in_dirty_tree(self):
        self.assertEqual(guard_cursor("git reset --hard", make_repo(True)), "deny")

    def test_cursor_guard_allows_discard_in_clean_tree(self):
        self.assertEqual(guard_cursor("git reset --hard", make_repo(False)), "allow")

    def test_codex_guard_uses_claude_format(self):
        self.assertEqual(guard("git checkout -- .", make_repo(True)), "deny")
        self.assertEqual(guard("git status", make_repo(True)), "allow")

    def test_cursor_session_card(self):
        root = make_repo(False)
        out = subprocess.run([sys.executable, str(SCRIPTS / "session_context.py"), "--cursor"], capture_output=True,
                             text=True, input=json.dumps({"workspace_roots": [str(root)]}), timeout=30)
        self.assertIn("[harness]", json.loads(out.stdout)["additional_context"])

    def run_agents(self, home, *args):
        out = subprocess.run([sys.executable, str(SCRIPTS / "agents.py"), *args, "--home", str(home)],
                             capture_output=True, text=True, timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        return out.stdout

    def test_install_adds_and_keeps(self):
        home = Path(tempfile.mkdtemp())
        (home / ".codex").mkdir()
        (home / ".codex" / "config.toml").write_text('model = "x"\n')
        (home / ".cursor").mkdir()
        (home / ".cursor" / "hooks.json").write_text(json.dumps({"version": 1, "hooks": {"afterFileEdit": [{"command": "mine"}]}}))
        (home / ".codex" / "skills" / "audit").mkdir(parents=True)
        self.run_agents(home, "install")
        codex = json.loads((home / ".codex" / "hooks.json").read_text())
        self.assertIn("guard.py", json.dumps(codex["hooks"]["PreToolUse"]))
        config = (home / ".codex" / "config.toml").read_text()
        self.assertTrue(config.startswith('model = "x"'))
        self.assertIn("[mcp_servers.cave]", config)
        cursor = json.loads((home / ".cursor" / "hooks.json").read_text())
        self.assertEqual(cursor["hooks"]["afterFileEdit"], [{"command": "mine"}])
        self.assertIn("--cursor", cursor["hooks"]["beforeShellExecution"][0]["command"])
        self.assertFalse((home / ".codex" / "skills" / "audit").is_symlink())
        self.assertTrue((home / ".codex" / "skills" / "compound").is_symlink())
        for name in ("next", "n", "brainstorm", "chat", "prompt"):  # unprefixed skills, in Claude and Codex
            source = SCRIPTS.parent / "personal-skills" / name
            for client in (".claude", ".codex"):
                link = home / client / "skills" / name
                self.assertTrue(link.is_symlink(), link)
                self.assertEqual(link.resolve(), source)
        self.assertFalse((home / ".claude" / "skills" / "audit").exists())  # plugin skills stay harness:audit
        for name in ("scout.md", "reviewer.md"):
            self.assertTrue((home / ".claude" / "agents" / name).is_symlink(), name)
        self.assertIn("cave", json.loads((home / ".cursor" / "mcp.json").read_text())["mcpServers"])
        before = {p: p.read_bytes() for p in home.rglob("*") if p.is_file()}
        self.assertNotIn("added", self.run_agents(home, "install"))
        self.assertEqual(before, {p: p.read_bytes() for p in home.rglob("*") if p.is_file()})

    def test_broken_config_is_left_alone(self):
        home = Path(tempfile.mkdtemp())
        (home / ".cursor").mkdir()
        (home / ".cursor" / "hooks.json").write_text("{not json")
        self.assertIn("left alone", self.run_agents(home, "install"))
        self.assertEqual((home / ".cursor" / "hooks.json").read_text(), "{not json")

    def test_skills_are_shared_by_every_agent(self):
        root = Path(tempfile.mkdtemp())
        subprocess.run([sys.executable, str(SCRIPTS / "init.py"), "python", str(root)], capture_output=True, check=True)
        self.assertTrue((root / ".agents" / "skills" / "plan" / "SKILL.md").is_file())
        link = root / ".claude" / "skills" / "plan"
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), (root / ".agents" / "skills" / "plan").resolve())

def debrief(event, root, sid, **fields):
    return run("debrief.py", {"hook_event_name": event, "session_id": sid, "cwd": str(root), **fields},
               HARNESS_STATE=STATE)


STATE = tempfile.mkdtemp()


class DebriefTest(unittest.TestCase):
    def turn(self, root, sid, work=None, message="Done: x. Try next: \"y\"", **stop):
        debrief("UserPromptSubmit", root, sid)
        if work:
            work()
        return debrief("Stop", root, sid, last_assistant_message=message, **stop)

    def test_edit_turn_shows_files_and_unverified_check(self):
        root = make_repo(False)
        (root / "Makefile").write_text("verify:\n\ttrue\n")
        subprocess.run(["git", "-C", str(root), "add", "."], check=True)
        out = self.turn(root, "s1", lambda: (root / "a.txt").write_text("one\ntwo\n"))
        text = out["systemMessage"]
        self.assertIn("a.txt (+", text)
        self.assertIn("Check    unverified · no check event observed. Run make verify", text)
        self.assertIn("Time", text)
        self.assertNotIn("Risk", text)
        self.assertNotIn("hookSpecificOutput", out)

    def test_check_after_edit_reports_observation_only(self):
        root = make_repo(False)
        for event in ("PostToolUse", "PostToolUseFailure"):
            def work(event=event):
                (root / "a.txt").write_text(event)
                debrief("PostToolUse", root, "s2" + event, tool_name="Edit", tool_input={"file_path": str(root / "a.txt")})
                debrief(event, root, "s2" + event, tool_name="Bash", tool_input={"command": "python3 -m pytest -q"})
            text = self.turn(root, "s2" + event, work)["systemMessage"]
            self.assertIn("Check    unverified", text)
            self.assertEqual("tool failure" in text, event == "PostToolUseFailure")
            self.assertNotIn("passed", text)

    def test_conversation_turn_is_silent(self):
        root = make_repo(True)  # dirt from before the turn is not this turn's work
        self.assertIsNone(self.turn(root, "s3", message="Just an answer."))

    def test_check_only_turn_counts_as_building(self):
        root = make_repo(False)
        work = lambda: debrief("PostToolUse", root, "s3b", tool_name="Bash", tool_input={"command": "make test"})
        text = self.turn(root, "s3b", work)["systemMessage"]
        self.assertTrue(text.startswith("Time"), text)
        self.assertIn("Check    unverified", text)
        self.assertNotIn("Files", text)

    def test_subagents_show_with_time_and_verdict(self):
        root = make_repo(False)
        def work():
            debrief("SubagentStart", root, "sa", agent_id="a1", agent_type="scout")
            debrief("SubagentStop", root, "sa", agent_id="a1", agent_type="scout", last_assistant_message="files...")
            debrief("SubagentStart", root, "sa", agent_id="a2", agent_type="reviewer")
            debrief("SubagentStop", root, "sa", agent_id="a2", agent_type="reviewer",
                    last_assistant_message="...\nVerdict: fix first (2 issues)")
            (root / "a.txt").write_text("x\n")
        text = self.turn(root, "sa", work)["systemMessage"]
        self.assertRegex(text, r"Agents   scout 0m \d\ds · reviewer 0m \d\ds \(2 issues\)")

    def test_subagent_only_turn_shows_just_agents(self):
        root = make_repo(True)
        def work():
            debrief("SubagentStart", root, "sb", agent_id="b1", agent_type="scout")
            debrief("SubagentStop", root, "sb", agent_id="b1", agent_type="reviewer", last_assistant_message="Verdict: ship")
            debrief("SubagentStart", root, "sb", agent_id="b2", agent_type="Explore")
        out = self.turn(root, "sb", work, message="Just an answer.")
        self.assertEqual(out["systemMessage"], "Agents   reviewer 0m 00s (ship) · 1 still running")

    def test_risky_and_deleted_paths_are_flagged(self):
        root = make_repo(False)
        def work():
            (root / "migrations").mkdir()
            (root / "migrations" / "0001.sql").write_text("drop table x;")
            (root / "a.txt").unlink()
        text = self.turn(root, "s4", work)["systemMessage"]
        self.assertIn("Risk     ", text)
        self.assertIn("migrations/0001.sql", text)
        self.assertIn("a.txt (deleted)", text)

    def test_rename_shows_new_name(self):
        root = make_repo(False)
        text = self.turn(root, "s11", lambda: subprocess.run(["git", "-C", str(root), "mv", "a.txt", "b c.txt"], check=True))
        self.assertIn("b c.txt", text["systemMessage"])

    def test_missing_story_gets_one_nudge(self):
        root = make_repo(False)
        out = self.turn(root, "s5", lambda: (root / "a.txt").write_text("x"), message="I changed a file.")
        self.assertIn("no debrief", out["hookSpecificOutput"]["additionalContext"])
        again = debrief("Stop", root, "s5", last_assistant_message="still none", stop_hook_active=True)
        self.assertIsNone(again)

    def test_limits_session_and_queue(self):
        root = make_repo(False)
        (Path(STATE) / "limits.json").write_text(json.dumps({"five_hour": {"used_percentage": 20, "resets_at": 1}}))
        debrief("UserPromptSubmit", root, "s6")
        (Path(STATE) / "limits.json").write_text(json.dumps({"five_hour": {"used_percentage": 24, "resets_at": 1},
                                                             "seven_day": {"used_percentage": 41}}))
        (root / ".harness").mkdir()
        (root / ".harness" / "next.md").write_text("# Next\n- [x] a · 2026-11-18\n- [~] b · done: t\n- [ ] c · done: t\n")
        text = debrief("Stop", root, "s6", last_assistant_message="Try next")["systemMessage"]  # new files = a build turn
        self.assertIn("5h +4% (now 24%)", text)
        self.assertIn("week 41%", text)
        self.assertIn("Queue    1/3 done · now: b", text)
        self.assertNotIn("Session", text)
        self.assertIn("Session  2 turns", self.turn(root, "s6", lambda: (root / "a.txt").write_text("2"))["systemMessage"])

    def test_high_context_asks_for_handoff(self):
        root = make_repo(False)
        (Path(STATE) / "context").mkdir(exist_ok=True)
        (Path(STATE) / "context" / "s7.json").write_text('{"used_percentage": 72}')
        self.assertIn("Handoff", debrief("UserPromptSubmit", root, "s7")["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(debrief("UserPromptSubmit", root, "s7-low"))

    def test_tokens_from_transcript(self):
        root = make_repo(False)
        transcript = root / "t.jsonl"
        transcript.write_text("")
        debrief("UserPromptSubmit", root, "s8", transcript_path=str(transcript))
        usage = {"input_tokens": 1000, "cache_read_input_tokens": 9000, "output_tokens": 500}
        entry = {"type": "assistant", "requestId": "r1", "message": {"usage": usage}}
        transcript.write_text("\n".join(json.dumps(entry) for _ in range(3)) + "\n")  # same request, counted once
        (root / "a.txt").write_text("edited")
        self.assertIn("≈10k tokens", debrief("Stop", root, "s8", transcript_path=str(transcript))["systemMessage"])

    def test_bad_input_and_switch_off_stay_quiet(self):
        out = subprocess.run([sys.executable, str(SCRIPTS / "debrief.py")], input="not json", capture_output=True, text=True)
        self.assertEqual((out.returncode, out.stdout), (0, ""))
        root = make_repo(False)
        debrief("UserPromptSubmit", root, "s9")
        self.assertIsNone(run("debrief.py", {"hook_event_name": "Stop", "session_id": "s9", "cwd": str(root)},
                              HARNESS_DEBRIEF="0"))

    def mode_note(self, root, sid, prompt):
        out = debrief("UserPromptSubmit", root, sid, prompt=prompt)
        return out["hookSpecificOutput"]["additionalContext"] if out else ""

    def test_mode_starts_repeats_and_ends(self):
        root = make_repo(False)
        self.assertEqual(self.mode_note(root, "m1", "what do you think?"), "")
        self.assertIn("Best bet", self.mode_note(root, "m1", "/brainstorm onboarding"))
        self.assertIn("Brainstorm mode is on", self.mode_note(root, "m1", "more ideas please"))
        self.assertEqual(self.mode_note(root, "m1", "ok, build it"), "")
        self.assertEqual(self.mode_note(root, "m1", "next question"), "")

    def test_modes_switch_and_chat_clears(self):
        root = make_repo(False)
        self.assertIn("Hypothesis", self.mode_note(root, "m2", "/diagnose login 500s"))
        self.assertIn("Findings", self.mode_note(root, "m2", "/critique"))  # a new mode replaces the old one
        self.assertIn("Critique mode", self.mode_note(root, "m2", "can you fixate on auth"))  # "fix it" is not a substring here
        self.assertEqual(self.mode_note(root, "m2", "/chat"), "")
        self.assertIn("ELI5", self.mode_note(root, "m2", "/learn hooks"))
        self.assertEqual(self.mode_note(root, "m2", "normal mode"), "")

    def test_session_end_removes_ledger(self):
        root = make_repo(False)
        debrief("UserPromptSubmit", root, "s10")
        debrief("SessionEnd", root, "s10")
        self.assertIsNone(debrief("Stop", root, "s10"))

    def test_statusline_tap(self):
        payload = {"session_id": "tap", "rate_limits": {"five_hour": {"used_percentage": 5}},
                   "context_window": {"used_percentage": 33}}
        out = subprocess.run([sys.executable, str(SCRIPTS / "statusline_tap.py")], input=json.dumps(payload),
                             capture_output=True, text=True, env={**os.environ, "HARNESS_STATE": STATE})
        self.assertEqual((out.returncode, out.stdout), (0, ""))
        self.assertEqual(json.loads((Path(STATE) / "context" / "tap.json").read_text())["used_percentage"], 33)


class NextQueueTest(unittest.TestCase):
    def q(self, root, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / "next.py"), "--repo", str(root), *args],
                              capture_output=True, text=True)

    def test_add_start_done_pick(self):
        root = Path(tempfile.mkdtemp())
        self.assertEqual(self.q(root, "add", "First", "--done", "make verify", "--size", "45m").returncode, 0)
        self.q(root, "add", "Ask Ian", "--done", "answer", "--needs", "Ian")
        self.q(root, "add", "Third", "--done", "test_third")
        self.assertIn("1. [ ] First", self.q(root, "pick").stdout)
        self.q(root, "start", "1")
        self.assertNotEqual(self.q(root, "start", "3").returncode, 0)  # WIP limit is one
        self.q(root, "done")
        self.assertIn("3. [ ] Third", self.q(root, "pick").stdout)  # skips the item that needs Ian
        self.assertIn("Queue 1/3 done", self.q(root, "list").stdout)
        self.assertEqual(self.q(root, "check").stdout.strip(), "ok")

    def test_rejects_items_without_a_check(self):
        root = Path(tempfile.mkdtemp())
        self.assertNotEqual(self.q(root, "add", "Vague idea").returncode, 0)
        (root / ".harness").mkdir()
        (root / ".harness" / "next.md").write_text("# Next\n- [ ] no check\n- [~] a · done: t\n- [~] b · done: t\nrandom\n")
        out = self.q(root, "check")
        self.assertEqual(out.returncode, 1)
        for needle in ("no `done:` check", "2 items in progress", "not a queue item"):
            self.assertIn(needle, out.stdout)


class McpTest(unittest.TestCase):
    def test_handshake_and_call(self):
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "harness_audit", "arguments": {"path": str(make_repo(False))}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "nope", "arguments": {}}},
        ]
        out = subprocess.run([sys.executable, str(SCRIPTS / "cave_mcp.py")], input="\n".join(map(json.dumps, messages)) + "\n",
                             capture_output=True, text=True, timeout=30)
        replies = [json.loads(l) for l in out.stdout.splitlines()]
        self.assertEqual([r["id"] for r in replies], [1, 2, 3, 4])
        self.assertEqual(replies[0]["result"]["serverInfo"]["name"], "cave")
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in replies[1]["result"]["tools"]))
        self.assertIn("score", replies[2]["result"]["content"][0]["text"])
        self.assertIn("error", replies[3])


if __name__ == "__main__":
    unittest.main()
