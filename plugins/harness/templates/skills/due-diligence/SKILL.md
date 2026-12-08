---
name: due-diligence
description: Check that a proposed feature or plan for {{project}} does not duplicate something that already exists, before any new code is written. Searches docs, specs and code for prior art, then recommends use, extend, compose or build new. Use before implementing a new capability or when checking for duplicate technology.
---
<!-- harness-template: due-diligence v1. Edit freely; this copy belongs to {{project}}. -->

# Due Diligence

**Don't build parallel technology.** Before creating anything new, prove {{project}} doesn't already have it, or isn't one connection away from it.

> **The cardinal sin:** building a second version of something the codebase already does. Every duplicate is maintenance, confusion and drift.

## This project

| | |
|---|---|
| Product | {{what}} |
| Stack | {{stack}} |
| Must not | {{must_not}} |

## The ladder (stop at the first rung that works)

1. **Use** an existing module, component or service as-is.
2. **Extend** an existing one with a small change.
3. **Compose** two existing pieces.
4. **Use the platform:** the standard library, the framework, or a native feature.
5. **Add a well-known dependency** (ask first).
6. **Build new**, only when every rung above fails, with the reason written down.

```
❌ "I need events, so I'll write an EventBus."  → search for an existing event or signal system first
❌ "I need search, so I'll build a search service." → search for an existing index or query helper first
✅ Search → find the gap → extend or connect
```

## Phase 1: Inventory

Build a short map of what exists. Don't read everything; list it.

```bash
ls; cat README.md PRODUCT.md AGENTS.md 2>/dev/null | head -80
git ls-files | sed 's|/[^/]*$||' | sort | uniq -c | sort -rn | head -30
```

Write down the main modules or folders and one line on what each owns.

## Phase 2: Search for prior art

Search with 3 to 5 synonyms for the capability, not just one word.

1. **Docs and specs:** `grep -rniE "word1|word2|word3" docs/ documentation/ specs/ README.md`
2. **Code:** `git grep -niE "word1|word2|word3"`
3. **Names:** `git ls-files | grep -iE "word1|word2"`
4. **Dependencies:** check `package.json` / `pyproject.toml` / `requirements.txt` for a library that already does it.
5. **History:** `git log --oneline -i --grep="word1"` for removed or attempted versions.

## Phase 3: Checklist

- [ ] Searched docs, code, file names, dependencies and history
- [ ] Used at least 3 synonyms
- [ ] Checked the standard library and framework for a built-in
- [ ] If something similar exists, read it, not just its name
- [ ] The recommendation names the exact file to use or extend

## Phase 4: Report

```markdown
## 🔍 Due Diligence: [feature]

### Summary
Recommendation: USE / EXTEND / COMPOSE / PLATFORM / DEPENDENCY / BUILD NEW

### What already exists
| Capability | Where | Fit |
|---|---|---|

### Recommended approach
[the rung, the files, the smallest change]

### Integration points
### Duplicate-technology risks
### If building new: why every rung above failed
```

## Anti-patterns

- **Not invented here:** "Mine will be cleaner." Cleaner and duplicate is still duplicate.
- **"Faster to build new":** true for a day, false for a year.
- **"I didn't know it existed":** that is what this skill is for.
- **Different name, same thing:** a `Notifier` next to an existing `Messenger`.
