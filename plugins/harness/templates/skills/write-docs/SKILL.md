---
name: write-docs
description: Write documentation for work just completed in {{project}}, covering components, features, decisions and setup, with every claim checked against the code. Use when the user asks to document code or write docs, or right after a feature is built.
---
<!-- harness-template: write-docs v1. Edit freely; this copy belongs to {{project}}. -->

# Write Documentation

**Documentation is for the next person, who might be you in six months, or an agent with no memory.** Every word earns its place. Every claim is checked against the code.

## This project

| | |
|---|---|
| Product | {{what}} |
| For | {{who}} |
| Docs live in | `{{docs_dir}}` |
| Agent instructions | `AGENTS.md` |

## Steps

1. **Find what was built:** new or changed features, components, commands, config, decisions.
2. **Find where it belongs:**

| Kind | Where |
|---|---|
| What it is, how to run it | `README.md` |
| Architecture and decisions | `{{docs_dir}}architecture.md` (or one decision file per choice) |
| How-to guides | `{{docs_dir}}guides/` |
| Component or module usage | next to the code, or `{{docs_dir}}` |
| Rules an agent must follow | `AGENTS.md`, one line each, only if a mistake would otherwise repeat |
| Why a line of code is odd | an inline comment |

3. **Update before you add.** Edit the existing page rather than writing a second one about the same thing.
4. **Verify every claim.** Run every command and code example you write. If you can't verify it, don't write it.
5. **Cross-link** related pages.

## Writing rules

- Lead with what the reader needs to do, then the why.
- Short sentences. One idea per paragraph.
- Name real files, real commands and real outputs.
- Document decisions with the alternative you rejected and why.
- No marketing tone in technical docs.

## Templates

**Feature**

```markdown
## Feature name
What it does, in one sentence.
### Use it
Steps or a command.
### How it works
Files involved and data flow.
### Decisions
What we chose, what we rejected, why.
```

**Component or module**

```markdown
## Name
One-line purpose.
### Usage
A minimal working example.
### Options / props
| Name | Type | Default | Meaning |
### Notes
Edge cases, accessibility, performance.
```

## Checklist

- [ ] Every new feature or module is documented somewhere a reader would look
- [ ] Every command and example was run
- [ ] Existing pages updated, no duplicates created
- [ ] Decisions include the rejected alternative
- [ ] Nothing contradicts `PRODUCT.md` or `AGENTS.md`
