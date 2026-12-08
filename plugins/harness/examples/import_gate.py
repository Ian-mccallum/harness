"""Owner adapter for the harness static import invariant. Copy to trusted grade.py."""

import ast
import json
import sys
from pathlib import Path


def local_name(module):
    for prefix in ("plugins.harness.scripts.", "harness.scripts.", "scripts."):
        if module.startswith(prefix):
            return module[len(prefix):].split(".")[0]
    return module.split(".")[0]


def edges(text):
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            yield from (local_name(n.name) for n in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module in (None, "plugins.harness.scripts", "harness.scripts", "scripts"):
                yield from (n.name for n in node.names)
            else:
                yield local_name(node.module)


def reachable(graph, start):
    seen, todo = set(), [start]
    while todo:
        name = todo.pop()
        if name not in seen:
            seen.add(name)
            todo.extend(graph.get(name, ()))
    return seen


PORTABLE = {"policy", "handoff", "verify_candidate", "portable"}
HOOKS = {"session_context", "guard", "debrief", "log_skill", "statusline_tap"}


def violations(graph):
    for name in PORTABLE:
        for dep in (reachable(graph, name) & graph.keys()) - PORTABLE:
            yield name, dep
    for name in HOOKS:
        for dep in reachable(graph, name) & (PORTABLE | {"init", "agents", "skills"}):
            yield name, dep


def inspect(root):
    graph = {p.stem: set(edges(p.read_text())) for p in root.glob("*.py")}
    return {
        "modules_present": not ((PORTABLE | HOOKS) - graph.keys()),
        "allowed_imports": not list(violations(graph)),
    }


if __name__ == "__main__":
    print(json.dumps({"imports": inspect(Path(sys.argv[1]) / "plugins/harness/scripts")}))
