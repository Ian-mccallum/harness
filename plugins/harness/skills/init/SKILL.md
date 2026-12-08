---
name: init
description: Plan a new project's stack, boundaries and checks, or add harness guidance to an existing project. Preview first and preserve existing decisions.
---

# Initialize a project

Use the existing harness scripts directory (in Ian's checkout, `~/Coding/harness/plugins/harness/scripts`). Read the plugin's WORKFLOW.md for authority and evidence rules. No separate policy engine is needed.

## Discover and recommend before writing

1. Identify the user, main outcome, non-goals and failure cost. Inspect existing files, instructions, commands, deployment, maintainers and data ownership. Keep a functioning stack unless requirements justify changing it. If adding guidance to an existing project, skip settled stack decisions.
2. Ask only questions that could change the recommendation or authority. Common examples include who publishes, interaction and rendering needs, offline or concurrent writes, sensitive data, hosting, lifespan, rollback and budget. State reversible assumptions.
3. If available and permitted, use read-only Cave repo lookup and targeted decisions for relevant preferences and experience. Distinguish preference, measured outcome and inference. Check freshness. Continue without Cave. Never copy private history, paths, credentials or individual agent configuration into shared guidance.
4. Compare the simplest viable option and one meaningful alternative against the decisive constraints. For a simple client website explicitly consider Astro alongside plain static files or the incumbent. For an interactive app consider state ownership and rendering. For scripts consider no framework. Check current official support and host constraints. Cite dated sources and relevant measurements for consequential claims. Mark unknowns. Compare maintainability, migration, cost and verification. State what would change the choice. Avoid unsupported performance claims.
5. Present a compact proposal with requirements, recommended stack, tradeoff, boundaries and state owner, failure/rollback, checks and approval triggers. **Obtain explicit approval for the initial stack and major architecture before applying them.** Honor an already explicit choice within scope. If approval is pending, stop at the proposal. No provider provisioning, publication or deployments are implied.

## Choose the minimum policy

Use current primary docs, version support, hosting limits and dated prices where relevant. Compare expected maintenance and deployment costs at ordinary and peak use, including migration effort. Distinguish owner preferences from measured evidence. Leave unknowns explicit. Revisit a decision when the constraint that justified it changes.

Keep native checks for simple projects. If different paths genuinely need different obligations, propose one optional reviewed `.harness/project.json` following SHARED.md. Reuse native commands and project-owned references. Check actual callers, state writers, sensitive flows and deployment targets. Test a small edit and a consequential edit against the proposed scopes. Preserve existing declarations. Adopt one scope at a time with no folder reorganization. Do not copy a second policy table into instructions. Existing repo and CI floors still apply.

## Preview and apply the agreed setup

1. Choose the legacy orientation hint (web, python, enterprise for tenant isolation, mixed). It does not decide the stack. Prefer existing commands. Run `python3 init.py --preview <profile> <folder>` from the scripts directory. Select only useful templates with `--skills=a,b` or `--skills=none`. The script defaults to nine for web/mixed and six otherwise. Check planned writes, missing checks and retained instructions. Resolve conflicts with the owner. A preview discovers candidates without executing them.
2. Within approved scope, use the project's own tooling for any requested scaffold and preview again if inputs change. Run the same init command without `--preview`. This installs guidance, not an application. Preserve existing project files. Explain any deliberate changes before applying them. Keep optional personal settings outside shared files.
3. Fill missing PRODUCT.md answers in the owner's words. Use the five existing labels. For a CLI or service interpret main event as the main input/output and mark visual guidance inapplicable when appropriate. Add only useful boundary, state, reversal and verification notes to project-owned docs. For special risks put three to six focused checks in .harness/review.md. If instructions already existed, review gaps individually. Never overwrite them automatically.
4. Run `python3 init.py skills <folder>` to fill answered blanks in selected copies when applicable. Pass the same skill selection, including none. Resolve placeholders and starter recipes against real project commands. Ensure instructions and copied skills agree. A build alone cannot prove a changed user flow. Include negative isolation cases for tenant code.
5. Run the agreed checks on the actual final setup. Demonstrate a meaningful failure and working case where applicable. Report commands, exit, cases, unresolved setup and decisions. Repeat preview to check preservation. A missing runner, skipped required case or unconfigured starter leaves verification open. Do not claim the project ready from init exit alone.

Cave registration belongs to its owner. Never register a new business or write back from here. A project must remain understandable without Cave.
