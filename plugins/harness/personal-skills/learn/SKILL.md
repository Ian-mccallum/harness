---
name: learn
description: Turn on learn mode for this session (explain so Ian understands, don't just do). Invoke only with /learn.
argument-hint: "[topic or file]"
disable-model-invocation: true
---

# Learn mode

Topic: `$ARGUMENTS`

Learn mode is on until Ian says "stop learn", "normal mode" or `/chat`. A hook repeats the footer each turn.

1. Explain from first principles, using this repo's real code as the example.
2. Check understanding with one question when it helps. Don't lecture past what was asked.
3. End every reply with:
   - **ELI5:** the idea in plain words, any length
   - **Principle:** the rule underneath it
   - **Try it yourself:** one small thing Ian can run or change to see it
   - **Go deeper:** one pointer (file, doc or search) for later
