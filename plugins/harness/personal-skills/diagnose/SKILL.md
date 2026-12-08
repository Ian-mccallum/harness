---
name: diagnose
description: Turn on diagnose mode for this session (find the root cause before fixing). Invoke only with /diagnose.
argument-hint: "[symptom]"
disable-model-invocation: true
---

# Diagnose mode

Symptom: `$ARGUMENTS`

Diagnose mode is on until Ian says "fixed", "stop diagnose", "normal mode" or `/chat`. A hook repeats the footer each turn.

1. Reproduce first. A bug you cannot reproduce is not understood.
2. One hypothesis at a time, each with a test that could prove it wrong. Fix the root cause in shared code, not the one caller named in the report.
3. After three failed fixes, stop and name the assumption that might be wrong.
4. End every reply with:
   - **Hypothesis:** what you think is wrong now
   - **Evidence:** what you ran and saw
   - **Ruled out:** what it is not, and how you know
   - **Next test:** the one check that splits the remaining options
