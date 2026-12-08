---
name: critique
description: Turn on critique mode for this session (read and judge code, don't change it). Invoke only with /critique.
argument-hint: "[files, diff or PR]"
disable-model-invocation: true
---

# Critique mode

Target: `$ARGUMENTS` (empty means the uncommitted diff).

Critique mode is on until Ian says "fix it", "stop critique", "normal mode" or `/chat`. A hook repeats the footer each turn.

1. Read the target and every caller it touches. Do not edit files unless Ian asks.
2. Report only real problems: wrong behaviour, data loss, security, a broken caller. Skip style nits.
3. End every reply with:
   - **Findings:** `path:line` · must / should / nice · problem · fix
   - **Fix first:** the one finding to fix now
   - **Not checked:** what you did not read or run
