---
name: plan
description: Turn a discussed feature for {{project}} into a rigorous, actionable spec covering requirements, experience, architecture and phased implementation steps. Use when the user wants to plan, spec, or architect a feature before building it.
---
<!-- harness-template: plan v1. Edit freely; this copy belongs to {{project}}. -->

# Plan Feature

**Architect it before you build it.** Take the feature from the conversation above and turn it into a spec someone could build without asking you a question.

## This project

| | |
|---|---|
| Product | {{what}} |
| For | {{who}} |
| Main event | {{main_event}} |
| Look and voice | {{look}} |
| Must not | {{must_not}} |
| Stack | {{stack}} |
| Proves it works | `{{verify}}` |

## ⚠️ Plan in order

Each decision feeds the next. Planning out of order produces specs that contradict themselves.

```
❌ Designing components before knowing the data
❌ Choosing motion before the layout exists
✅ Requirements → experience → architecture → phases
```

## Step 1: Understand the feature

- **What** is it?
- **Why** does it exist? Which problem of {{who}} does it solve?
- **How** should it feel? (in the project's look: {{look}})
- **Done** means what, in one observable sentence?

If any answer is a guess, ask before going further.

## Step 2: Requirements

- **Functional:** what it must do
- **Experience:** how it should look and feel
- **Technical:** performance, accessibility, compatibility, data
- **Content:** copy, media, data it needs
- **Must not:** restate the project rules that apply ({{must_not}})

## Step 3: Experience

- User flow, step by step, including empty, loading and error states
{{#web}}
- Layout, type, colour and spacing, using existing tokens
- Motion and micro-interactions
- Mobile, tablet and desktop behaviour
{{/web}}
{{#python}}
- Interface: CLI flags, function signatures, API endpoints, or config
- Error messages a user will actually read
{{/python}}

## Step 4: Architecture

- **Reuse first:** which existing modules, components or services does this build on? (Run the `due-diligence` skill if unsure.)
- **New pieces:** the smallest set of new files or modules, and why each one is needed
- **Data flow:** where state lives and how it moves
{{#enterprise}}
- **Tenant boundary:** where tenant scope is enforced, and the test that proves one tenant cannot see another's data
{{/enterprise}}
- **Performance and accessibility** decisions

## Step 5: Phases

Break the build into phases that each end in something working and verifiable:

| Phase | Delivers | Verified by |
|---|---|---|
| 1 | Smallest end-to-end slice | a failing-then-passing test, or the page used |
| 2 | ... | ... |

List dependencies and anything needed from the user (assets, accounts, decisions).

## Checklist

- [ ] Purpose and "done" are defined in observable terms
- [ ] Every state is covered (empty, loading, error, success)
- [ ] Reuse was checked before new pieces were added
- [ ] Each phase has its own verification
- [ ] Nothing breaks the project's must-not rules
- [ ] Open questions are listed, not guessed

## Output format

```markdown
## 📋 Feature Plan: [Name]

### Overview
### Done means
### Requirements
### Experience
### Architecture (reuse / new)
### Phases (with verification)
### Dependencies and open questions
### Testing strategy
```
