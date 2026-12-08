import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/harness"
S = PLUGIN / "scripts"
sys.path.insert(0, str(S))
import policy


class Cases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.repo = self.home / "example project"
        self.repo.mkdir()
        self.git("init", "-q")
        self.env = dict(os.environ, HOME=str(self.home), HARNESS_STATE=str(self.home / "state"))

    def git(self, *args):
        return subprocess.check_output(
            [
                "git",
                "-C",
                self.repo,
                "-c",
                "user.name=test",
                "-c",
                "user.email=a@example.org",
                "-c",
                "commit.gpgsign=false",
                "-c",
                "core.hooksPath=/dev/null",
                *args,
            ],
            text=True,
        ).strip()

    def cli(self, name, *args, ok=True, scripts=S):
        p = subprocess.run(
            [sys.executable, "-I", scripts / (name + ".py"), *map(str, args)],
            cwd=self.repo,
            env=self.env,
            capture_output=True,
            check=False,
            text=True,
            timeout=15,
        )
        self.assertEqual(p.returncode == 0, ok, (p.stdout, p.stderr))
        return p.stdout

    def test_scenarios(self):
        cases = [
            ("astro", "src/pages/index.astro", "browser"),
            ("automation", "convert.py", "roundtrip"),
            ("saas", "api/auth/login.py", "isolation"),
            ("stateful", "db/migrations/add.sql", "restore"),
            ("agents", "hooks/start.py", "adapters"),
        ]
        for name, path, check in cases:
            p = policy.load(PLUGIN / "examples" / (name + ".json"))
            minor = policy.resolve(p, ["docs/spelling.md"])
            self.assertEqual(minor["checks"], ["base"])
            self.assertEqual(minor["approval"], [])
            self.assertIn(check, policy.resolve(p, [path])["checks"])
        self.assertEqual(
            set(policy.resolve(p, ["hooks/start.py", "policy/core.py"])["checks"]),
            {"base", "adapters", "integrity"},
        )
        self.assertIn("owner", policy.resolve(p, ["policy/core.py"])["approval"])

    def test_invalid_and_legacy(self):
        self.assertIn("legacy", self.cli("policy", ".", "a"))
        path = self.repo / ".harness/project.json"
        path.parent.mkdir()
        for bad in ['{"schema":1,"schema":2}', "{}", '{"schema":1,"allow":true}']:
            path.write_text(bad)
            self.cli("policy", ".", "a", ok=False)
            self.cli("init", "--preview", "python", self.repo, ok=False)
        path.write_bytes((PLUGIN / "examples/astro.json").read_bytes())
        self.assertIn("project.json", self.cli("init", "--preview", "web", self.repo))
        self.cli("policy", ".", "../escape", ok=False)

    def test_handoff(self):
        def h(*args, **kw):
            return json.loads(self.cli("handoff", "T", *args, **kw))

        self.assertEqual(
            h("save", "0", "running", "inspect delivery", "--owner", "A", "--goal", "repair")[
                "generation"
            ],
            1,
        )
        self.assertIn("reconcile", h("show")["resume"])
        self.cli("handoff", "T", "save", "0", "paused", "lost", "--owner", "A", ok=False)
        f = self.repo / "item"
        f.write_text("new")
        self.assertTrue(h("show")["stale"])
        self.cli("handoff", "T", "save", "1", "failed", "retry", "--owner", "B", ok=False)
        h(
            "save",
            "1",
            "failed",
            "inspect failure",
            "--owner",
            "A",
            "--transfer",
            "B",
            "--note",
            "exit 2",
        )
        self.assertEqual(h("show")["owner"], "B")
        self.assertFalse(h("show")["stale"])
        f.write_text("changed")
        self.assertTrue(h("show")["stale"])
        self.assertEqual(len(h("history")), 2)
        self.cli("handoff", "T", "save", "2", "verified", "ok", "--owner", "B", ok=False)

    def test_portable(self):
        dest = self.home / "clean"
        self.cli("portable", dest)
        self.assertFalse((dest / ".mcp.json").exists())
        self.assertFalse((dest / "scripts/common.py").exists())
        self.assertFalse(any(p.is_symlink() for p in dest.rglob("*")))
        path = self.repo / ".harness/project.json"
        path.parent.mkdir()
        path.write_bytes((PLUGIN / "examples/astro.json").read_bytes())
        args = ("policy", ".", "src/pages/index.astro")
        self.assertEqual(self.cli(*args), self.cli(*args, scripts=dest / "scripts"))
        self.cli("portable", dest, ok=False)

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def test_external_gate(self):
        f = self.repo / "value"
        f.write_text("bad")
        tests = self.repo / "tests"
        tests.mkdir()
        (tests / "case").write_text("retained")
        base = self.commit()
        owner = self.home / "owner"
        owner.mkdir()
        grader = owner / "grade.py"
        good = 'import pathlib,sys,json\nprint(json.dumps({"base": {"value": (pathlib.Path(sys.argv[1])/"value").read_text()=="good"}}))'
        grader.write_text(good)
        contract = {"base": base, "required": ["base"], "cases": {"base": ["value"]}, "protect": []}

        def grade(commit, ok=False):
            (owner / "contract.json").write_text(json.dumps(contract))
            out = self.cli("verify_candidate", self.repo, commit, owner, ok=ok)
            return json.loads(out)

        self.assertFalse(grade(base)["passed"])
        f.write_text("good")
        rev = self.commit()
        f.write_text("dirty")
        self.assertTrue(grade(rev, True)["passed"])
        for bad in [
            'print("{}")',
            'print("passed")',
            good + "\nsys.exit(1)",
            'print(\'{"base":{"value":1}}\')',
        ]:
            grader.write_text(bad)
            self.assertFalse(grade(rev)["passed"])
        grader.write_text(good)
        (tests / "case").unlink()
        f.write_text("good")
        changed = self.commit()
        self.assertIn("tests/case", grade(changed)["protected_changes"])
        contract["review"] = {"commit": changed, "owner": "maintainer", "reason": "replacement fixture"}
        self.assertTrue(grade(changed, True)["passed"])
        f.write_text("bad")
        self.assertFalse(grade(self.commit())["passed"])
        self.assertGreaterEqual(len(list((owner / "runs").glob("*.json"))), 9)

    def test_diff_keeps_base_obligations_and_new_paths(self):
        path = self.repo / policy.FILE
        path.parent.mkdir()
        path.write_bytes((PLUGIN / "examples/saas.json").read_bytes())
        old = self.repo / "api/auth/login.py"
        old.parent.mkdir(parents=True)
        old.touch()
        base = self.commit()
        old.unlink()
        path.write_bytes((PLUGIN / "examples/astro.json").read_bytes())
        new = self.repo / "src/page.astro"
        new.parent.mkdir()
        new.touch()
        plan = json.loads(self.cli("policy", self.repo, "--base", base))
        self.assertEqual(set(plan["checks"]), {"base", "browser", "isolation"})
        self.assertIn("security-owner", plan["approval"])
        self.assertIn("policy-owner", plan["approval"])
        path.unlink()
        self.assertIn("isolation", json.loads(self.cli("policy", self.repo, "--base", base))["checks"])

    def test_uncertain_requires_reconciliation(self):
        self.cli(
            "handoff",
            "T",
            "save",
            "0",
            "uncertain",
            "query provider",
            "--owner",
            "A",
            "--goal",
            "send once",
        )
        args = ("handoff", "T", "save", "1", "running", "continue", "--owner", "A")
        self.cli(*args, ok=False)
        self.cli(*args, "--reconciled", "provider confirmed no delivery")

    def test_protected_policy_removal_retains_old_gate(self):
        path = self.repo / policy.FILE
        path.parent.mkdir()
        path.write_bytes((PLUGIN / "examples/saas.json").read_bytes())
        base = self.commit()
        path.unlink()
        item = self.repo / "api/auth/login.py"
        item.parent.mkdir(parents=True)
        item.touch()
        rev = self.commit()
        owner = self.home / "authority"
        owner.mkdir()
        contract = {
            "base": base,
            "required": ["base"],
            "cases": {"base": ["case"]},
            "protect": [],
            "review": {"commit": rev, "owner": "owner", "reason": "proposal"},
        }
        (owner / "contract.json").write_text(json.dumps(contract))
        (owner / "grade.py").write_text('print(\'{"base":{"case":true}}\')')
        result = json.loads(self.cli("verify_candidate", self.repo, rev, owner, ok=False))
        self.assertIn("isolation", result["error"])
        item.unlink()
        item.symlink_to("/etc/passwd")
        linked = self.commit()
        result = json.loads(self.cli("verify_candidate", self.repo, linked, owner, ok=False))
        self.assertIn("unsupported link", result["error"])

    def test_canonical_sha256_and_duplicate_tree(self):
        sha = self.home / "sha"
        init = subprocess.run(
            ["git", "init", "-q", "--object-format=sha256", sha], capture_output=True, check=False
        )
        if init.returncode == 0:
            original = self.repo
            self.repo = sha
            (sha / "value").touch()
            full = self.commit()
            import verify_candidate as gate

            self.assertIn("value", gate.tree(sha, full))
            with self.assertRaises(ValueError):
                gate.tree(sha, full[:40])
            self.repo = original
        import verify_candidate as gate

        (self.repo / "test_value").write_text("good")
        rev = self.commit()
        oid = self.git("rev-parse", rev + ":test_value")
        entry = b"100644 test_value\0" + bytes.fromhex(oid)
        tree = (
            subprocess.check_output(
                ["git", "-C", self.repo, "hash-object", "--literally", "-w", "-t", "tree", "--stdin"],
                input=entry + entry,
            )
            .decode()
            .strip()
        )
        malformed = self.git("commit-tree", tree, "-p", rev, "-m", "duplicate")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            gate.tree(self.repo, malformed)

    def test_worker_report_and_grader_cannot_override_owner(self):
        (self.repo / "grade.py").write_text('print(\'{"base":{"case":true}}\')')
        (self.repo / "result.json").write_text('{"passed":true}')
        base = self.commit()
        owner = self.home / "owner"
        owner.mkdir()
        (owner / "contract.json").write_text(
            json.dumps({"base": base, "required": ["base"], "cases": {"base": ["case"]}, "protect": []})
        )
        (owner / "grade.py").write_text('print(\'{"base":{"case":false}}\')')
        report = json.loads(self.cli("verify_candidate", self.repo, base, owner, ok=False))
        self.assertFalse(report["passed"])
        self.assertFalse(report["observed"]["base"]["case"])
        self.cli("verify_candidate", self.repo, base, self.repo, ok=False)

    def test_concurrent_claim_and_interrupted_attempt(self):
        args = [
            sys.executable,
            "-I",
            S / "handoff.py",
            "job",
            "save",
            "0",
            "running",
            "inspect",
            "--goal",
            "once",
            "--owner",
            "A",
        ]
        workers = [
            subprocess.Popen(
                args, cwd=self.repo, env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            for _ in range(2)
        ]
        self.assertEqual(sum(p.wait() == 0 for p in workers), 1)
        restored = json.loads(self.cli("handoff", "job", "show"))
        self.assertEqual(restored["generation"], 1)
        self.assertIn("reconcile", restored["resume"])

    def test_clean_install_parity_and_invalid_root(self):
        self.cli("policy", self.home / "missing", "a", ok=False)
        outputs = []
        for name in ("first", "second"):
            dest = self.home / name
            self.env["HOME"] = str(dest)
            self.cli("portable", dest)
            outputs.append(
                {str(p.relative_to(dest)): p.read_bytes() for p in dest.rglob("*") if p.is_file()}
            )
        self.assertEqual(outputs[0], outputs[1])
        for data in outputs[0].values():
            self.assertNotIn(b"/home/ian-", data)
            self.assertNotIn(b"CLAUDE_PLUGIN_DATA", data)

    def test_indirect_and_incremental_init(self):
        path = self.repo / policy.FILE
        path.parent.mkdir()
        path.write_bytes((PLUGIN / "examples/saas.json").read_bytes())
        args = (
            "policy",
            self.repo,
            "shared/helper.py",
            "--require",
            "isolation",
            "--approval",
            "security-owner",
        )
        plan = json.loads(self.cli(*args))
        self.assertEqual(set(plan["checks"]), {"base", "isolation"})
        self.assertEqual(plan["approval"], ["security-owner"])
        self.cli(*args, "--require", "unknown", ok=False)
        (self.repo / "Makefile").write_text("verify:\n\ttrue\n")
        before = path.read_bytes()
        self.cli("init", "python", "--skills=none", self.repo)
        instructions = (self.repo / "AGENTS.md").read_text()
        self.assertIn("make verify", instructions)
        self.assertIn(policy.FILE, instructions)
        self.assertEqual(path.read_bytes(), before)
