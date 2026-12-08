---
name: audit
description: Measure a repository's agent harness (instruction files, verify command, tests, CI, hooks, incident log) and fix the top gap. Use when starting work in a repo that feels unreliable for agents, when asked "is this repo agent-ready", or with --all for a portfolio scoreboard.
---

# Harness audit

A harness is everything around the model: **guides** that steer before it acts (AGENTS.md, specs, skills) and **sensors** that catch mistakes after (tests, linters, types, hooks, CI). Scripts measure; you judge.

1. Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/audit.py <repo-path>`. Add `--all` for every repo in Cave's registry, sorted worst first.
2. Read the GAP lines. Rank them by this order, not the script's: **verify command** > tests > instruction file > CI > hooks > everything else. A repo with no single verify command cannot run any loop safely. An unknown profile should be declared before a long loop, and it does not outrank a missing verify command.
3. Fix only the top gap unless asked for more. Read the repo's own AGENTS.md/PRODUCT.md first; this audit never overrides them.
   - Verify command: add a `verify` Makefile target or package script chaining the existing test, lint and typecheck commands. Run it; report the real exit code.
   - Instruction file: write a short AGENTS.md from what the repo actually contains (stack, how to run, how to verify, boundaries). Aim for about 100 lines. Hand-written beats generated, so draft it and ask Ian to correct it.
4. Re-run the audit and show the score change.

Do not pad instruction files. Each line costs tokens on every turn, and rules written only as prose are rarely enforced. If a rule matters, prefer a test or hook (see harness:compound).
