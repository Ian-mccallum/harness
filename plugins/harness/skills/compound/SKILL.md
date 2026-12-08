---
name: compound
description: Turn an agent mistake or a correction from Ian into a permanent fix (test, lint rule, hook, skill step, or instruction line) and log the incident. Use right after Ian corrects you, after a loop fails, or when the same mistake has happened twice.
---

# Compound: make each mistake impossible to repeat

Each time an agent makes a mistake, engineer a fix so it cannot happen again. Pick the **strongest mechanism that is cheap enough**:

| Rank | Mechanism | Use when |
|---|---|---|
| 1 | A failing test | The mistake produces wrong behaviour |
| 2 | Type, lint or schema rule | The mistake has a recognisable code shape |
| 3 | Hook (PreToolUse deny, PostToolUse check) | The mistake is an action, such as a command or a file edit |
| 4 | A skill step | The mistake is a missed step in a repeatable workflow |
| 5 | One line in AGENTS.md | Judgement only; prose is the weakest enforcement |

1. State the incident in one sentence: what happened and what should have happened.
2. Choose the mechanism. Use rank 5 only when ranks 1 to 4 do not fit, and say why.
3. Implement it in the repo where the mistake happened. For a test or hook, show it failing on the bad case and passing on the good case. Test both sides.
4. Append a row to `.harness/rules.md`. Create it with this header if missing:

   ```markdown
   | Date | Incident | Mechanism | Where | Retire when |
   |---|---|---|---|---|
   ```

   "Retire when" names the condition that makes the rule dead weight, such as "model stops doing X" or "module deleted". Rules without a reason to exist get removed.
5. If the lesson applies to every repo, add it to the harness plugin (`~/Coding/harness`) rather than copying it into each repo.
6. A test, lint rule, hook, or skill step can land after one demonstrated failure. A new sentence in `AGENTS.md` or a Cave fact cannot. Semantic text waits for Ian's confirmation, or for the same failure observed twice, and it keeps its evidence label. See `~/Coding/cave/research/agent-harness.md`.
