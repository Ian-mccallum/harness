---
name: security
description: Run a security audit of recent changes in {{project}} (OWASP Top 10, secrets, dependencies, and stack-specific checks), score the findings, and fix critical and high-severity issues. Use when the user asks for a security review, audit, or vulnerability check.
---
<!-- harness-template: security v1. Edit freely; this copy belongs to {{project}}. -->

# Security Audit

**Think like an attacker, fix like an owner.** Review the code changes above through a security lens. Don't just report: fix critical and high findings before finishing.

**Target score: 70/100 or better.**

## This project

| | |
|---|---|
| Product | {{what}} |
| For | {{who}} |
| Must not | {{must_not}} |
| Stack | {{stack}} |

Who could be harmed if this goes wrong? Write one sentence before starting. It sets severity.

## Step 1: Automated scan

```bash
gitleaks detect --source . --no-banner || true
{{#web}}
npm audit --omit=dev || true
{{/web}}
{{#python}}
pip-audit || true
{{/python}}
{{verify}}
```

If a tool is missing, say so and continue with the manual review. Do not install tools without asking.

## Step 2: OWASP Top 10

| # | Risk | Check |
|---|---|---|
| 1 | Broken access control | Every route or action checks who is asking |
| 2 | Cryptographic failures | HTTPS, secure cookies, no home-made crypto |
| 3 | Injection | Parameterised queries, escaped output, no shell string-building |
| 4 | Insecure design | Safe defaults, no debug mode in production |
| 5 | Misconfiguration | Security headers, least-privilege config |
| 6 | Vulnerable components | Lock file committed, no known-vulnerable versions |
| 7 | Auth failures | Session expiry, rate limits, no credentials in URLs |
| 8 | Integrity failures | Signed or pinned dependencies, SRI for CDN assets |
| 9 | Logging failures | Security events logged, no secrets or PII in logs |
| 10 | SSRF | Outbound URLs validated against an allowlist |

{{#web}}
## Step 3: Frontend checks

| Area | Check |
|---|---|
| XSS | No unsanitised `dangerouslySetInnerHTML` / `innerHTML` / `v-html` |
| CSP | Content-Security-Policy set; no `unsafe-inline` without a reason |
| Clickjacking | `frame-ancestors` or `X-Frame-Options` set |
| Secrets | No API keys or tokens in client bundles or `VITE_`/`NEXT_PUBLIC_` vars that shouldn't be public |
| External links | `rel="noopener noreferrer"` on `target="_blank"` |
| Embeds and media | iframes sandboxed, sources allowlisted |
| Open redirects | No user-controlled redirect targets |
| Forms | Validated client-side and server-side |
{{/web}}

{{#python}}
## Step 3: Backend checks

| Area | Check |
|---|---|
| Injection | No f-string SQL, no `shell=True` with user input, no `eval`/`exec` |
| Deserialisation | No `pickle`/`yaml.load` on untrusted data (use `yaml.safe_load`) |
| Paths | User input never builds file paths without normalising and checking the root |
| Secrets | Read from env or a secret store; `.env` is gitignored |
| Errors | No stack traces returned to clients |
| Timeouts | Every outbound request has a timeout |
{{/python}}

{{#enterprise}}
## Step 3b: Tenant isolation

| Check | How |
|---|---|
| Every query is tenant-scoped | Search for queries without the tenant filter |
| Tenant comes from the session, not the request body | Read the auth path |
| Cross-tenant test exists | A test where tenant A tries to read tenant B's data and fails |
| Background jobs keep tenant context | Check queue payloads and workers |

A test that stays inside one tenant does not prove isolation.
{{/enterprise}}

## Step 4: Score

```
Critical factors (40%):  ___/100
High priority (30%):     ___/100
Medium priority (20%):   ___/100
Low priority (10%):      ___/100
FINAL:                   ___/100

80+ ship · 70-79 ship with follow-up · 60-69 fix high first · under 60 do not ship
```

## Step 5: Fix

- Fix every 🔴 critical and 🟠 high finding now, each with a test that fails before the fix.
- List 🟡 medium and 🟢 low findings as follow-ups.

## Output format

```markdown
## 🔐 Security Audit: [scope]
Score: __/100

### 🔴 Critical   (fixed: file:line, test)
### 🟠 High       (fixed: file:line, test)
### 🟡 Medium     (follow-up)
### ✅ Strengths
### 📋 Recommendations
```

Run `{{verify}}` after the fixes.
