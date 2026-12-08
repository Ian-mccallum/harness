#!/usr/bin/env python3
"""Read-only MCP server (stdio, JSON-RPC 2.0) exposing Cave to any agent in any repo.

Works with Claude Code (via this plugin), Codex (`codex mcp add`) and Cursor.
Standard library only; it shells out to Cave's own CLI so Cave stays the authority.
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import audit, format_report  # noqa: E402
from common import cave_dir, cave_project, repo_root  # noqa: E402
from profiles import classify  # noqa: E402

PROTOCOL = "2025-06-18"
READ_ONLY = {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False}

TOOLS = [
    {"name": "cave_repo", "description": "Which Cave business and documents cover a repository. Call first when you need product, priority or business context for the repo you are in.",
     "inputSchema": {"type": "object", "properties": {"path": {"type": "string", "description": "Repository path; defaults to the server's working directory."}}}},
    {"name": "cave_search", "description": "Search Cave's portfolio knowledge (businesses, decisions, research) by keyword.",
     "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "cave_show", "description": "Show one Cave document or repository by stable id, e.g. business:clockwork.",
     "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}},
    {"name": "harness_audit", "description": "Measure a repository's harness: instruction files, verify command, tests, CI, hooks, incident log.",
     "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}}},
    {"name": "harness_profile", "description": "Classify a repository as web, python, enterprise, or mixed, and return the sensor that profile requires.",
     "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}}},
]
for tool in TOOLS:
    tool["annotations"] = READ_ONLY


def cave_cli(*args):
    script = cave_dir() / "scripts" / "cave.py"
    if not script.exists():
        return f"Cave not found at {cave_dir()}. Set HARNESS_CAVE_DIR."
    out = subprocess.run([sys.executable, str(script), *args], cwd=cave_dir(), capture_output=True, text=True, timeout=30)
    return (out.stdout + out.stderr).strip() or "(no output)"


def related_documents(repo_id, group):
    graph_path = cave_dir() / "generated" / "graph.json"
    try:
        graph = json.loads(graph_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    nodes = {n["id"]: n for n in graph.get("nodes", []) if n.get("kind") == "document"}
    hits = set()
    for node in nodes.values():
        if repo_id in node.get("sources", []):
            hits.add(node["id"])
    for edge in graph.get("edges", []):
        if edge.get("target") in (repo_id, group) and edge.get("source") in nodes:
            hits.add(edge["source"])
    return [f"{i}  {nodes[i].get('title', '')}  ({nodes[i].get('path', '')})" for i in sorted(hits)]


def call(name, args):
    if name == "cave_search":
        return cave_cli("search", args["query"])
    if name == "cave_show":
        return cave_cli("show", args["id"])
    path = Path(args.get("path") or ".").expanduser()
    if name == "harness_audit":
        return format_report(audit(path))
    if name == "harness_profile":
        found = classify(repo_root(path) or path)
        return f"{found['name']} ({found['source']})\n{found['line']}"
    if name == "cave_repo":
        project = cave_project(repo_root(path) or path)
        if not project:
            return f"{path} is not in Cave's registry ({cave_dir() / 'registry/projects.json'})."
        docs = related_documents(project["id"], project["group"])
        return "\n".join([
            f"{project['id']}: {project['title']} | group {project['group']} | role {project['role']}",
            project["summary"],
            "Cave documents:" if docs else "No Cave documents reference it yet.",
            *docs,
            "Cave summaries are navigation aids; the repo's own PRODUCT/AGENTS files stay authoritative.",
        ])
    raise KeyError(name)


def handle(message):
    method, mid = message.get("method"), message.get("id")
    if mid is None:
        return None  # notification
    if method == "initialize":
        result = {"protocolVersion": message.get("params", {}).get("protocolVersion", PROTOCOL),
                  "capabilities": {"tools": {}}, "serverInfo": {"name": "cave", "version": "0.1.0"}}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        params = message.get("params", {})
        try:
            text, error = call(params.get("name"), params.get("arguments") or {}), False
        except KeyError as exc:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"Unknown tool or argument: {exc}"}}
        except (OSError, subprocess.SubprocessError) as exc:
            text, error = f"Failed: {exc}", True
        result = {"content": [{"type": "text", "text": text}], "isError": error}
    elif method == "ping":
        result = {}
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def main():
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            response = handle(json.loads(line))
        except ValueError:
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
