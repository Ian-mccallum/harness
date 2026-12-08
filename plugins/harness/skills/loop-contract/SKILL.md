---
name: loop-contract
description: Write a loop contract (goal, measurable done, verifier command, constraints, budget) before any autonomous run with /goal, /loop, ralph-loop, routines or parallel agents. Use when Ian says "run until", "keep going", "overnight", "loop", "autonomously", or hands over a multi-step task with a checkable end state.
---

# Loop contract

The verifier is the bottleneck, not the model. Define done before writing instructions. Apply the plugin WORKFLOW.md approval and evidence rules. Continue routine reversible work within scope. Pause at consequential decisions. Separate independent execution from agent review.

1. **Pick the loop shape.**
   - Sequential and checkable (fix, migrate, refactor until green) → `/goal`.
   - Repeat on a clock (poll CI, triage, digest) → `/loop <interval>` or a scheduled routine.
   - Long job that outgrows one context → ralph-loop: fresh context each pass, progress kept in files and git.
   - Many independent pieces → parallel subagents or a dynamic workflow. Keep handoffs to four or fewer.
2. **Find or build the verifier.** Use a command with inspectable results, such as `make verify` or `npm test -- auth`. Run it now and confirm it **fails** for the right reason. For preserved behavior use a passing baseline and differential checks. Reject empty, skipped, stale or masked results. If no command exists, building one is the first task.
3. **Write `.harness/loops/<slug>.md`** in the repo:

   ```markdown
   ---
   status: active
   created: YYYY-MM-DD
   ---
   # <slug>
   Goal: <one sentence of intent>
   Done when: `<verifier command>` exits 0, and <other measurable end state>
   Must not change: <files, APIs, data, or behaviour to leave alone>
   Budget: <N> turns or <M> minutes
   Escalate to Ian when: <a decision that is his: product intent, spending, anything outward-facing>
   Progress log: (append one line per pass)
   ```

4. **Hand over the exact command**, with the check written into the condition, because the `/goal` evaluator only reads the transcript and runs nothing:

   `/goal <verifier> exits 0 on the final inputs, required cases actually ran and passed, output is shown, required approvals and independent evidence are present; <must-not-change> untouched; stop after <N> turns`

5. When the loop ends, set `status: done` or `status: abandoned`, give the reason, and run harness:compound for anything that went wrong.

Separate generator from verifier: the agent doing the work never declares its own success without the command's output. Uncommitted work stays protected. Commit or stash checkpoints between passes so a bad pass can be rolled back instead of fixed forward.
