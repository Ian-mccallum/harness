---
name: next
description: Run the next step. With no arguments, run the "Try next" prompt from the last debrief; otherwise pick from the repo's .harness/next.md queue. Invoke only with /next or /n.
argument-hint: "[pick | go | goal | add <task> --done <check> | list]"
disable-model-invocation: true
---

# /next

Arguments: `$ARGUMENTS`

The queue is `.harness/next.md`. Change it only through `python3 ~/Coding/harness/plugins/harness/scripts/next.py` (`list`, `pick`, `add`, `start`, `done`, `check`). Never edit the file by hand.

## No arguments: run the last Try next

1. Find the last `Try next:` prompt in this conversation and do it as if Ian had typed it.
2. If it needs a person (push, deploy, pay, send, decide), do not run it. Put it under **Needs you** and stop.
3. If there is no Try next, continue as `pick`.

## `pick` (or `go` to skip the confirm)

1. Get bearings: `git status --short`, `next.py list`, and the repo's verify command. A failing verify jumps the queue.
2. Uncommitted work from an unfinished item comes first: finish it or offer a commit. One item in progress at a time.
3. Run `next.py pick`. Show three lines: the item, why it is next, the size. Wait for yes unless the argument was `go`.
4. `next.py start <N>`.
5. Bigger than about an hour, or new ground: explore the repo, then research the SOTA approach that uses the fewest tokens and dependencies. Stay in the repo's stack. Very large: write a loop contract (harness:loop-contract) or use plan mode.
6. Run the item's `done:` check first and confirm it fails for the right reason. If it has no runnable check, write that check first.
7. Apply the plugin WORKFLOW.md approval rules. Run the check and required project checks on final inputs. Show exits and actual cases. Keep the item open for missing, empty, failed, skipped or stale required evidence, outstanding independent checks or missing approval. Hook events and reviewer verdicts cannot prove a pass.
8. `next.py done <N>`. Queue any follow-ups found with `next.py add`. End with the debrief, whose Try next is the next queue item.

## Other arguments

- `goal`: turn the open items into a loop contract with harness:loop-contract and hand back the exact `/goal` line, like "/goal bring <feature> to 100% complete: `<verify>` exits 0, every queue item [x], zero issues; stop after <N> turns".
- `add <task> --done <check> [--size 45m] [--needs Ian]`: pass it to `next.py add`.
- `list`: show `next.py list`.
