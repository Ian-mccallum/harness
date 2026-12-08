"""Keep personal dependencies out of portable tools and heavy tools off startup paths."""

import sys
import unittest
from pathlib import Path

S = Path(__file__).resolve().parents[1] / "plugins/harness/scripts"

sys.path.insert(0, str(S.parent / "examples"))
from import_gate import edges, inspect, violations


class Boundaries(unittest.TestCase):
    def test_transitive_control(self):
        graph = {
            "guard": list(edges("import helper as h")),
            "helper": list(edges("from policy import resolve")),
            "policy": list(edges("import common")),
            "common": [],
        }
        self.assertEqual(set(violations(graph)), {("guard", "policy"), ("policy", "common")})
        graph.update(helper=["json"], policy=["json"])
        self.assertEqual(list(violations(graph)), [])

    def test_dependency_directions(self):
        self.assertEqual(inspect(S), {"modules_present": True, "allowed_imports": True})

    def test_qualified_imports(self):
        for statement in ("from plugins.harness.scripts import policy as p",
                          "import scripts.policy", "from .policy import resolve"):
            self.assertIn("policy", set(edges(statement)))
        self.assertNotIn("policy", set(edges("from unrelated import policy")))
