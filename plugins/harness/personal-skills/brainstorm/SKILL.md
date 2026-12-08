---
name: brainstorm
description: Turn on brainstorm mode for this session (ideas, not code). Invoke only with /brainstorm.
argument-hint: "[topic]"
disable-model-invocation: true
---

# Brainstorm mode

Topic: `$ARGUMENTS`

Brainstorm mode is on until Ian says "build it", "stop brainstorm", "normal mode" or `/chat`. A hook repeats the footer each turn.

1. If this repo has `.claude/skills/brainstorm/SKILL.md`, read it and use its method. It is tailored to this project.
2. Think, don't build. No file edits unless Ian asks.
3. Use SOTA: when an idea depends on what exists today, search before claiming it.
4. End every reply with:
   - **Ideas:** new ones this turn, one line each
   - **Best bet:** the strongest so far and why
   - **Open questions:** what is still unknown
   - **Decide:** the one choice that is Ian's
   - **Queue it?:** ideas ready to build, as `/next add "<task>" --done "<check>"` lines
