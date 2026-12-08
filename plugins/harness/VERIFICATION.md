# Independent owner verification

The authority is the owner-controlled process and its private result channel. A copied JSON file, a model verdict and an agent-run local command have no authority. This version requires a direct owner rerun or a protected job whose result the owner reads directly. No signatures or automated merge permissions are configured.

## Set up once outside the writer's reach

1. Use a separate account or isolated trusted runner. Install reviewed tool bytes there. Maintain an owner-controlled Git mirror with trusted configuration, clean environment and full history. Fetch candidate objects without executing contributor hooks or workflows. Never use an implementer's checkout, Python install, runner arguments, report storage or permissions as your authority.
2. Keep an owner-only directory with contract.json and grade.py. Freeze these and tool versions before implementation. Protect the base commit, task-specific required checks, test IDs, fixtures and all transitive dependencies. Use a fresh immutable directory per revision of the contract. Keep prior failures. Restrict who can report required status. The tool cannot create or authenticate that isolation.
3. Choose the exact full integration commit yourself. Run the following from a trusted directory. Require direct exit zero and inspect the new attempt under authority/runs. A missing output, interruption, untrusted channel or different revision stays unresolved. Re-evaluate after any relevant change. Never accept a historical pass by filename alone.

```sh
python3 -I "$TOOL/scripts/verify_candidate.py" /trusted/mirror.git FULL_COMMIT /trusted/authority
```

Example owner contract for a data-only schema check, replacing BASE with a full ancestor commit ID.

```json
{"base":"BASE","required":["schema"],"cases":{"schema":["version"]},"protect":["schema/**","ci/**"]}
```

Example self-contained grade.py for this single check.

```python
import json, pathlib, sys
source = pathlib.Path(sys.argv[1])
data = json.loads((source / 'format.json').read_text())
print(json.dumps({'schema': {'version': data.get('version') == 'v1'}}))
```

The adapter receives a fresh tree of literal committed blobs and a JSON array of required IDs on stdin. It must independently observe every expected case, return exactly the requested nested boolean map and exit zero. Missing, extra, skipped, malformed or false results block the gate. A nonzero exit overrides convincing output. This proves only the named checks. Record environment identity and evidence alongside each run. Use a reviewed adapter and lock its dependencies. Treat all candidate content as hostile data. **Never import, build or run candidate code in the authority process.** For execution tests use an existing disposable isolated service without secrets, writable evaluator access or verdict credentials. Observe behavior from outside. If unavailable, report that gap. No general-purpose execution sandbox ships here.

Include all task-specific additions in required. The runner unions mandatory owner IDs with scopes from both committed policies using the actual changed paths. It never executes candidate recipes. Owners must add indirect effects and bind every ID to real checks. Compare changed definitions even if a name stays the same. Required role approvals remain separate from test results. This tool cannot decide authorization or grant a merge.

Changes to common test, fixture, workflow and policy paths or owner-specified protect patterns require an external contract review object with commit, owner and reason. Inspect the actual diff, deletions, suppressions and transitive inputs. Extend protect for project conventions. For legitimate changes retain old checks, run replacements separately and document the owner-approved transition. A review entry allows evaluation of that specific diff. It never excuses failing cases. If an old contract is intentionally retired, retain its result and require explicit owner approval for the new contract. A writer cannot provide this exception to a correctly isolated authority.

The mirror must pass strict Git object validation. Only committed regular files are supported. No working-tree certification, submodules, symbolic links, checkout transforms, network provisioning or implicit deployment. Include actual large-file content and build inputs separately when needed. One Git read per blob favors small projects. Bound resources at the runner for hostile or large inputs. Preserve old contract versions and roll back by choosing a prior trusted installation and rerunning. Without separate control label all evidence local.

The harness itself uses a static import invariant. Its own source distribution includes examples/import_gate.py, a data-only adapter for that particular layout. The neutral install omits this project-specific example. Copy a reviewed version to the authority directory as grade.py before the writer starts. Set required to ["imports"] and cases to {"imports":["modules_present","allowed_imports"]}. Protect the adapter and relevant scripts. The same rule runs locally in tests/test_architecture.py. The independent copy continues to evaluate the original rule even when a candidate edits its own tests. Language-specific rules for other projects belong in those projects.
