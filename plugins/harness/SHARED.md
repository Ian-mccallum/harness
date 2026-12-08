# Portable project tools · 0.10.0

Use Python 3.9+ and Git on Linux or macOS, or Linux through WSL. Run commands from the project root with TOOL set to the absolute installed directory. No account, personal agent settings, credentials or memory service is required. The installer copies neutral files to a new folder without modifying clients. Share that folder through an approved private channel. Pin its digest and the project revision together. Remove it from use by pointing back to the prior version. Keep private settings outside the project.

## Select evidence

Start with existing project instructions, tests and CI. For a simple project these may suffice. When different areas require different checks, commit one reviewed .harness/project.json. The examples are illustrative. Substitute runnable project commands. The example base whitespace check is only a small floor and misses new untracked files. Always verify changed behavior. A working-tree diff command is unsuitable as a protected evaluator.

```sh
python3 -I "$TOOL/scripts/policy.py" . docs/spelling.md
python3 -I "$TOOL/scripts/policy.py" . api/auth/login.py
python3 -I "$TOOL/scripts/policy.py" . --base HEAD
```

Schema 1 requires project identity, named checks with argv and optional relative cwd, and nonempty always IDs. Optional capabilities and context describe project traits and navigation. Scope paths are case-sensitive slash patterns. Double star matches zero or more whole segments. Every match adds checks and approval roles. No setting grants access, replaces host restrictions or waives a project floor. The command explains decisions without running repository code. Invalid policy is unresolved. Missing policy leaves the native workflow intact. Keep owners and architecture in their existing documents. Reference them through context. Add scopes for known state writers, public consumers and high-risk flows.

With --base at the Git root the planner retains both declarations, includes staged and working changes, both rename paths and nonignored untracked files. Supply additional affected paths explicitly. For indirect risk add a declared check and role, e.g. `--require isolation --approval security-owner`. Neither flag can subtract a requirement. Carry task additions into the independent owner contract. Without a base only the current declaration and supplied paths are considered. Output can include private filenames. Keep it local.

Use task intent, actual diff, deletions, both rename paths and affected callers. Add checks for indirect effects and broaden on uncertainty. Recompute after edits. Resolve from trusted base and proposed policy, keep both sets and review changes to definitions. For protected runs use VERIFICATION.md. A model may add cases or find omissions. Only actual execution establishes check results.

| Example | Same spelling correction | Different exposed behavior |
|---|---|---|
| Astro client site | Base and text inspection | Page change adds browser flow, keyboard and layout inspection |
| Python conversion script | Same | Conversion adds round trip, invalid input and overwrite safety |
| SaaS | Same | Auth adds tenant isolation and security owner |
| Stateful application | Same | Migration adds restore and compatibility, data owner and destructive approval if applicable |
| Agent infrastructure | Same | Shared hooks add adapter coverage. Policy edits require integrity checks and owner |

Use one writer for routine work. Reserve independent review for consequential reasoning or unfamiliar boundaries. Require separate deterministic execution for elevated exposure. Obtain explicit owner approval before major architecture, initial stack, destructive operations, breaking public contracts, production deployment, material permission changes, weaker verification or changes to shared cross-project rules. Reuse existing authorization within its scope.

## Resume safely

The project owns policy and durable intent. The assignment or loop owns scope. One named lead owns execution per checkout and task. Reference the assignment instead of copying its queue. Keep credentials, private preferences and durable knowledge in their original stores. The following commands are explicit checkpoints. No background process records progress.

```sh
python3 -I "$TOOL/scripts/handoff.py" T7 save 0 running 'inspect pending delivery' --owner alice --goal 'issue 7'
python3 -I "$TOOL/scripts/handoff.py" T7 show
python3 -I "$TOOL/scripts/handoff.py" T7 save 1 failed 'resolve timeout before retry' --owner alice --transfer bob --note 'attempt 1, result unknown'
python3 -I "$TOOL/scripts/handoff.py" T7 history
```

Save before side effects and after milestones, failures or changed ownership. Include the operation reference, evidence location, unresolved approvals and remaining budget in a sanitized note. A crash leaves the last complete generation. Treat running or uncertain as interrupted until reconciled. Inspect actual side effects and final files before retry. Leaving uncertain requires --reconciled with evidence. Never infer success from a checkpoint. Generation conflicts require rereading. Owner names coordinate cooperative writers and provide no authentication.

The local SQLite history lives under HARNESS_STATE or ~/.local/state/harness. Keep it private and off synchronized folders. Fingerprints include HEAD and tracked plus nonignored untracked working bytes, executable state and link targets. Ignored inputs, index-only differences, external services and concurrent edits need separate inspection. Nested repositories are unsupported. Hashing costs a full scan and runs only on request. For another machine transfer an approved commit and sanitized show output, reconcile with the assignment, start a new local generation and rerun checks. Never merge live databases. Retain only as long as needed and archive or retire the private store under local retention rules.

## Mechanical boundaries

For this toolset a Python AST test rejects static import paths from startup hooks into installation or optional tools and from portable tools into personal modules. Dynamic loading, subprocesses and data access require separate review. In other projects use existing compiler visibility, restricted imports, schema compatibility or integration checks. Add the native command to applicable scopes only when it protects a real invariant.
