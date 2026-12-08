---
name: cave-context
description: Pull Ian's portfolio and business context from Cave for the current repo (which business it serves, priority, decisions, open questions). Use when a task needs to know why this repo exists, who it is for, or how it relates to Clockwork, ianOS or other projects.
---

# Cave context

Cave (`~/Coding/cave`) is the shared index of Ian's projects. Beat the Clock / Clockwork comes first; ianOS is where coordination and useful knowledge end up.

1. Call the `cave_repo` MCP tool with the repo path. If MCP is unavailable, run `python3 ~/Coding/cave/scripts/cave.py show <repo-id>` from the Cave directory.
2. Read only the documents the task needs (`cave_show <id>`). `cave_search <term>` finds others.
3. Treat Cave as navigation, not authority. The repo's own PRODUCT.md, AGENTS.md and code win when they disagree. Report the disagreement; do not resolve it silently.
4. Keep confirmed decisions, observed facts and proposals distinct when you repeat them.

Writing back to Cave follows Cave's own AGENTS.md: frontmatter, typed relations, then `python3 scripts/cave.py build && python3 scripts/cave.py validate`. Never copy credentials, customer rows or transcripts into Cave.
