# Economics and packaging

Use for pricing calculations and material scope changes. Arithmetic tests sustainability; it does not discover willingness to pay.

## Economic floor

Use the same billing period throughout:

- `C`: included costs: delivery labor at a chosen internal cost/opportunity rate, variable vendors, support, expected rework, fixed transaction charges and any explicitly included overhead allocation.
- `f`: revenue-proportional fees, as a fraction.
- `m`: chosen target margin after the costs included in `C`, as a fraction.
- `P`: candidate price, excluding taxes collected for others.

```text
Target price floor = C / (1 - f - m)
Expected profit at P = P * (1 - f) - C
Expected margin at P = 1 - f - C / P
Break-even price = C / (1 - f)
```

Require `P > 0`, `0 <= f < 1`, and `0 <= m < 1 - f`. State which costs the margin includes; it is not automatically gross margin or net profit. Margin is not markup: a 40% margin on $120 of included costs with 3% fees needs about $210.53, not $168. Unknown costs stay explicit inputs or scenarios. Do not treat the seller's time as free.

Calculate setup separately. Count each build/onboarding cost once. If setup is waived or recovered over future months, show the recovery period and retention risk privately. A founding offer can intentionally fall below target, but state the tradeoff and review point rather than claiming its economics work.

## Complete workload

```text
Delivery effort per period = sum(units * effort per complete unit)
                          + support + reports + meetings
                          + expected revisions/rework + maintenance
```

Count the full handoff, not only generation or rendering. Content services may require retrieval, selection, editing, checks, covers, captions, revisions, scheduling and failure recovery. A quick software draft is not the whole managed service.

Calculate expected and demanding plausible cases. Weekly delivery can mean four or five batches in a calendar month; annual planning averages 52/12 weeks per month. Include coordination for additional channels, brands or approval owners. A maximum batch of seven items is not seven equally simple tasks.

Removing public hours changes capacity-based selling into scoped delivery, not an invisible clock. Measure effort privately; transparently discuss future scope/pricing if needed. Never charge from a removed threshold retroactively. Increasing quantity requires checking the new maximum, while preserving user-selected prices unless repricing is authorized.

## Defensible price range

Combine:

1. **Economics:** cost floor and capacity scenarios, with uncertainty visible.
2. **Buyer value/alternatives:** their actual workload, substitutes, desired reliability, available budget and priority. Do not invent their wage or assume every saved minute becomes revenue.
3. **Real decisions:** paid pilots, proposals accepted/declined, scope tradeoffs and budget conversations. Friendly feedback establishes interest, not a ceiling price.

Current comparable competitors can bound alternatives. Compare responsibility, human work, quality, setup and remaining buyer effort as well as price. A managed service and automation software are different purchases; explain the responsibility assumed without disparaging the tool.

Do not price at a fixed percentage of hypothetical upside by default. Quantified value needs a credible baseline, attribution, horizon and buyer belief. If affordable price and sustainable scope do not overlap, reduce scope, phase delivery, change the model or decline. Persuasion does not repair impossible economics.

## Commercial models

| Model | Good fit | Important boundary |
|---|---|---|
| Fixed project | Defined result and acceptance | Inputs, changes, completion and handover |
| Recurring deliverables | Repeatable managed work | Units/period, quality, variability, revisions and approvals |
| Capacity/hourly retainer | Uncertain advisory or specialist work | Capacity, prioritization, rates and overages |
| Software subscription | Repeatable access | Usage, seats, support and operating limits |
| Usage pricing | Costs/value scale with a measurable unit | Meter, minimums and bill predictability |
| Performance pricing | Measurable attributable outcome | Baseline, controllable factors, data and downside allocation |

Combine models only when responsibility becomes clearer. Setup plus monthly service can fit; several unrelated charges bundled into “one number” can still confuse.

## Trials, free months and discounts

Ask what uncertainty is resolved, who bears the delivery cost, when paid billing starts, what success means and what ends or renews. Terms must be explicit and authorized.

- A bounded paid pilot can test the actual workflow and fit.
- A free software trial can suit low marginal cost and meaningful evaluation.
- A free month of labor-heavy service may consume the hardest onboarding work without testing willingness to pay.
- Founding rates need a real reason, scope and agreed duration/review; no fabricated scarcity or invented standard price.
- Discounts may trade for less scope, genuinely lower costs or a different commitment. Do not invent a contractual commitment on the user's behalf to justify one.

There is no universal winner. Billing after usable setup and a free month are different choices. Adapt to economics, risk, stage and user preference.

## Meaningful packages

Distinguish self-service/access, managed execution and deeper hands-on work when those differences are real. Specify the buyer's role. Do not disguise a cheaper tier's inability to meet the buyer's actual must-have workflow. Faster response, deeper analysis and action on findings can differentiate tiers; a report alone may not justify a large jump.

For shared packages, separate total from optional payer split and settle competing priorities. “Included at no charge” is an inclusion, not an invented saving. Removing a time cap is not evidence that every change, extra brand or new system build is included.
