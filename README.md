# harness

Ian's personal agent harness: one Claude Code plugin that gives every repo the same **guides** (context before acting) and **sensors** (feedback after acting). Agent = Model + Harness.

## Optional P1 tools

[Milestones and evidence](reports/adaptive-harness/p1-results.md) · [Shared usage](plugins/harness/SHARED.md) · [Independent execution](plugins/harness/VERIFICATION.md)

To prepare a neutral directory for a teammate, run `python3 plugins/harness/scripts/portable.py /new/version-directory`. Distribute only that output after review. It leaves client settings alone. Existing projects can adopt one scoped policy or a checkpoint without reinstalling anything. The personal installer below remains separate.

## Verification and approval

Read the [working agreement](plugins/harness/WORKFLOW.md) before changing code. Routine reversible work can proceed within scope. Consequential changes require explicit owner approval. Every code change needs evidence appropriate to its exposure. Tool results, independent reruns, agent review and human authorization answer different questions. The hooks provide observations and accident prevention. Enforce permissions and release gates separately.

Preview setup with `python3 plugins/harness/scripts/init.py --preview web /path/to/project --skills=none`. Removing the preview flag writes starter guidance. A detected command or generated starter still needs exercising. Existing declarations are preserved and a conflicting profile stops setup. The [init skill](plugins/harness/skills/init/SKILL.md) handles stack discovery and approval.

This installation is personal. Keep Cave, user settings and personal agents private. Native Ubuntu and macOS are the targets, with WSL for Windows. See the P1 evidence above for scope and platform limits.

## What it does

| Piece | Kind | What happens |
|---|---|---|
| Session card | SessionStart hook | Every session opens with: branch, uncommitted count, the Cave business this repo serves, the verify command, active loop contracts, and the repo profile. Pointers only. |
| Work guard | PreToolUse hook | Blocks `reset --hard`, `clean -f`, `checkout .`, `restore .`, `stash drop` **only when the tree is dirty**; blocks plain force push and `rm -rf` of `/`, `~`, `.` or the repo root. Each denial tells the agent the safe alternative. |
| Usage log | PostToolUse hook | Records guard blocks and skill runs to `~/.claude/plugins/data/harness-ian-harness/events.jsonl`, so rules that never fire can be removed. |
| Debrief | UserPromptSubmit + PostToolUse + Stop hooks | At the end of every building turn you see observations including files touched (+/− lines), possible check events and reported failures, risky paths, a commit nudge, queue progress, turn time, tokens and plan-limit usage. The session card asks the model to end every building turn with Done / Why / ELI5 / Learn / Needs you / Next / Try next. If files changed and the story is missing, the Stop hook asks once. `HARNESS_DEBRIEF=0` turns the facts off. |
| Modes | Personal skills + UserPromptSubmit hook | Chat is the default: plain answers, no footer, no facts. A turn that changes files or runs a check gets the debrief on its own. `/brainstorm`, `/critique`, `/diagnose` and `/learn` start a mode whose footer the hook repeats each turn until "stop <mode>", "normal mode", `/chat`, or the mode's exit word ("build it", "fix it", "fixed"). `/review` and `/debug` are Claude Code built-ins, hence the names. |
| Subagents | `personal-agents/` + SubagentStart/Stop hooks | `scout` (same model as the main session, read-only) does wide reading and returns a short summary. `reviewer` (Sonnet, read-only) checks the diff against `AGENTS.md` and the repo's `.harness/review.md`, then ends with a verdict. A repo's `.claude/agents/<name>.md` overrides either one. The debrief shows `Agents   scout 20s · reviewer 1m (2 issues)`. |
| `/next` (`/n`) | Personal skill + `next.py` | No arguments: runs the last debrief's Try next. `pick`: takes the next item from `.harness/next.md` (one line per item, each with a `done:` check, one in progress at a time), proves the check fails, builds, verifies, ticks it. `goal` writes the loop contract and `/goal` line. Only `next.py` edits the queue. |
| `prompt` | Personal skill | Turns a rough idea or draft into one copy-ready AI prompt. Try `/prompt write a fresh-chat handoff for the work above` in Claude Code or Cursor, or use `$prompt` in Codex. A bare invocation uses the latest clear task or draft in the conversation. |
| `harness:audit` | Skill + script | Scores a repo and fixes the top gap. `--all` ranks every Cave repo. |
| `harness:loop-contract` | Skill | Before `/goal`, `/loop`, ralph-loop or parallel agents: writes `.harness/loops/<slug>.md` with done criteria, a verifier that fails first, a budget, and the exact `/goal` line. |
| `harness:compound` | Skill | After a mistake: pick the strongest fix (test > lint > hook > skill > prose), implement it, log it in `.harness/rules.md` with a retire condition. |
| `harness:profile` | Skill + script | Classifies the repo as web, python, enterprise, or mixed and names the sensor that can prove done. Declare it in `.harness/profile`. |
| `harness:init` | Skill + script | On a new folder, writes the profile and starter files, then copies generic skills from `templates/skills/` into `.claude/skills/` and fills them from `PRODUCT.md` (ui, delight and marketing for web, plus brainstorm, plan, due-diligence, security, write-tests and write-docs). Say `init my harness` and describe the project. Existing `AGENTS.md` and skill folders are left alone; `init.py skills` fills only the blanks. |
| `price-and-package` | Personal skill | Buyer context, delivery evidence, sustainable pricing and clear scope for products or services. Use `/price-and-package` in Claude or `$price-and-package` in Codex; linked from one source by `make agents`. |
| `harness:cave-context` + `cave` MCP | Skill + MCP server | `cave_repo`, `cave_search`, `cave_show`, `harness_audit`, `harness_profile`. Read-only access to Cave from any repo and any agent. |

## Plan-limit usage in the debrief

Hooks never see `rate_limits`; only the statusline does. Pipe your statusline input through the tap and keep your statusline as is:

```bash
input=$(cat); printf '%s' "$input" | python3 ~/Coding/harness/plugins/harness/scripts/statusline_tap.py; ...
```

## Install (user scope, all repos)

```bash
claude plugin marketplace add ~/Coding/harness
claude plugin install harness@ian-harness
```

Uninstall with `claude plugin uninstall harness@ian-harness`.

## Works in Claude Code, Codex and Cursor

Run `make agents` once per machine, and again after adding a harness skill. It also links `plugins/harness/personal-skills/` into `~/.claude/skills/`, so `/next`, `/n` and the mode commands need no `harness:` prefix, and links `personal-agents/` into `~/.claude/agents/`. It only adds entries, and `agents.py status` shows what is wired.

| Piece | Claude Code | Codex | Cursor |
|---|---|---|---|
| `AGENTS.md` | through `CLAUDE.md` | native | native |
| Session card + work guard | plugin hooks | `~/.codex/hooks.json` (approve once with `/hooks`) | `~/.cursor/hooks.json` (`--cursor` adapter) |
| Harness skills | plugin | `~/.codex/skills/` links | reads `~/.codex/skills/` |
| Repo skills from init | `.claude/skills/` links | `.agents/skills/` | both |
| Cave MCP | plugin | `[mcp_servers.cave]` in `~/.codex/config.toml` | `~/.cursor/mcp.json` |

The debrief facts are Claude Code only for now; Codex and Cursor get the debrief instruction through the session card. Codex and Cursor hooks run the scripts in this checkout, so changes here are live there without a version bump. Claude Code still needs the plugin update below.

## Develop

`make verify` runs the unit tests (both sides of every guard rule, MCP handshake) and `claude plugin validate`. Set `HARNESS_CAVE_DIR` if Cave moves.

## Historical proposals (superseded by the [reviewed roadmap](reports/adaptive-harness/design.md))

1. **Stop-hook verifier**: when a loop contract is active, run its verifier command at Stop and block until it exits 0. Not in the debrief hook: a slow suite at every stop breaks the 1-second hook budget, so it needs `asyncRewake`.
2. **Plugin evals** (`claude plugin eval`): check that each skill triggers on the right prompts and stays quiet on the wrong ones.
3. **Weekly harness review routine**: `audit.py --all` plus `events.jsonl` produce a ranked list of gaps and dead rules, filed to Cave.
4. **Publish to GitHub** so cloud sessions and other machines load the same harness.
