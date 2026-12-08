---
name: profile
description: Classify the current repo (web, python, enterprise, mixed) and load only that profile's sensor and working-memory limits. Use at the start of work in any repository, before a loop, and whenever the session card says the profile is unknown or the product isolates tenants.
---

# Repo profile

The harness anatomy is the same in every repo. The profile chooses the sensor that can prove done, and what may enter working memory. Run `python3 ~/Coding/harness/plugins/harness/scripts/profiles.py` on the repo root.

The reason for the anatomy lives in `~/Coding/cave/research/agent-harness.md`. Read it when you are about to promote a lesson, change the harness, or the profile is wrong. Do not paste that document into the session.

1. If the result is `unknown`, stop and write `.harness/profile` as one word: `web`, `python`, `enterprise`, or `mixed`. A declaration beats detection.
2. If the product isolates customers, organizations, or tenants and the result is not `enterprise`, write `enterprise`. A README that merely advertises multi-tenant software is not a signal; product intent and the tenant boundary are.
3. Hold only the working set below. Then name the verifier. If no verify command exists, building one is the first task (`harness:audit`). An autonomous run also needs `harness:loop-contract`.
4. A passing command proves only what it executed.

| Profile | Hold in working memory | Sensor | Not done when |
|---|---|---|---|
| web | The page, the components it uses, the route | The changed flow, exercised the way a user does it. A render is not enough | Copy was invented, or only the happy screenshot was checked |
| python | The module, its callers, the test | A test that fails on the bug and passes after the fix, then the repo verify command | Done was claimed from reading the code |
| enterprise | The authority model, the tenant key, the one feature | A test that crosses the tenant boundary and fails if another tenant's data leaks | The suite is green and never leaves one tenant |
| mixed | The boundary being changed, not both trees | The verify command. A UI change still needs the changed flow exercised | A unit test stands in for a broken screen, or the reverse |

## Promotion

After a mistake, `harness:compound` may add a test, lint rule, hook, or skill step. That is procedural memory, and one demonstrated failure is enough when both sides of the check are shown.

One episode does not become a Cave fact or a new sentence in `AGENTS.md`. Semantic text waits for Ian's confirmation, or for the same failure observed twice, and it stays labeled with how it was known. Inferred text stays inferred.
