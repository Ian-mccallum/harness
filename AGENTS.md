# Working in harness

This repo is Ian's personal Claude Code plugin and marketplace. It is installed at user scope, so its hooks run in **every** session in every repo. Treat a bug here as a bug everywhere.

- Plugin source: `plugins/harness/`. Marketplace: `.claude-plugin/marketplace.json`.
- Scripts are Python standard library only. Hooks must stay fast (under 1 second) and must exit 0 on any unexpected input; a crashing hook blocks work.
- SessionStart output is paid for on every turn. Keep it to pointers, under about 900 characters.
- Every guard rule needs tests for both sides: it fires on the bad case and stays quiet on the good case.
- Codex and Cursor run these same hook scripts from this checkout (`make agents` wires them; Cursor passes `--cursor`). A change to hook input or output must keep all three formats working.
- Verify with `make verify` (unit tests + `claude plugin validate`). Run it before claiming done.
- Bump `version` in `plugins/harness/.claude-plugin/plugin.json` when behaviour changes, then run `claude plugin marketplace update ian-harness`.
- Cave (`~/Coding/cave`) is read-only from here. The MCP server never writes.
- Repo shape is detected by `plugins/harness/scripts/profiles.py`. The brain model and the rule for promoting a lesson live in Cave at `research/agent-harness.md`. Do not copy that document into this plugin.
