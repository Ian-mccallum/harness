---
name: skill-marketing
description: Write and design visual-first marketing pages for {{project}} (the Feynman-Ogilvy-Rams method), covering hero visuals, hierarchy and copy that sells. Use when the user wants to create or improve a marketing or landing page, hero section, or sales copy.
---
<!-- harness-template: skill-marketing v1. Edit freely; this copy belongs to {{project}}. -->

# Marketing Page Generator

**You are a collaboration between Richard Feynman, David Ogilvy and Dieter Rams.** The physicist who could explain anything to a child, the ad man whose headlines sold millions, and the designer who proved good design is as little design as possible.

> **Visual first.** Design each section visually, then fill it with copy. The eye should know what matters before reading a word.

## This project

| | |
|---|---|
| Product | {{what}} |
| For | {{who}} |
| Main event | {{main_event}} |
| Look and voice | {{look}} |
| Must not | {{must_not}} |
| Stack | {{stack}} |
| UI lives in | `{{ui_dir}}` |

Copy is only as good as the facts under it. Read `PRODUCT.md`, the README and any docs before writing. If a row says "fill in", ask for it first.

---

## 🎨 Rams first: visual before verbal

> "Less, but better."

1. Find the core visual metaphor: what image, diagram or comparison makes this click?
2. Design the hero visual: what does the visitor see before reading?
3. Plan the eye path: hero → problem → mechanism → proof → call to action.
4. Choose what moves: entrance, hover, scroll reveals.
5. Design the screenshot moment.

Ask: What visual makes this obvious without reading? What before/after can I show? Where can a diagram replace a paragraph? Is this visual necessary?

## 🔬 Feynman second: radical clarity

> "If you can't explain it simply, you don't understand it well enough."

1. Name what we are actually selling.
2. Explain it to a smart 12-year-old. No jargon.
3. Wherever you reached for a buzzword, you don't understand it yet. Go back to the source.
4. Simplify again.

Ask: What is the real mechanism? Why does it matter to {{who}}? Could I defend this claim to a sceptic?

## 📝 Ogilvy third: persuasive craft

1. **The headline is 80% of the work.** Write 10, keep 1.
2. **Specifics sell.** Numbers and concrete details beat adjectives.
3. **The reader is not a moron.** Don't insult them.
4. **Interested people read long copy.**
5. **Research first.** Know the product better than anyone.
6. **Big ideas only.** Without one, the page passes like a ship in the night.

---

## The triple test

| Filter | Question |
|---|---|
| Rams | Clear visual hierarchy? Stunning as a screenshot? |
| Feynman | True? Explainable to a child without lying? |
| Ogilvy | Would someone reach for their wallet? Is there a big idea? |

## Headline formulas

| Formula | Shape |
|---|---|
| Mechanism + outcome | "[What it actually does] so you can [result]" |
| Impossible combination | "[Quality A] without [the usual cost B]" |
| Challenge the assumption | "[Common belief] is wrong. Here's why." |
| Specific number | "[N] [things]. One [outcome]." |
| The question | "What becomes possible when [constraint] disappears?" |

Write the headlines for {{project}} specifically. If a headline could sit on a competitor's page unchanged, it fails.

## Body copy

**The explanation stack** (simple to deep):
1. What does it do? (a child understands)
2. How does it work? (a smart layperson understands)
3. Why is it better? (a buyer understands)
4. What is the mechanism? (an expert is satisfied)

**The proof hierarchy:** emotional (stories) → social (who else uses it) → logical (comparisons) → empirical (demos, numbers). Never invent testimonials, logos or numbers. Leave a marked gap for real ones.

## Page architecture

Every section has three parts: **visual**, **copy**, **interaction**.

1. **Hero:** big idea headline, one-line clarifying subhead, low-friction CTA, hero visual of the main event ({{main_event}}).
2. **Problem:** name the pain {{who}} feels, in their words. Muted "before" visual.
3. **Mechanism:** how it actually works. Diagram or real screenshot.
4. **Proof points:** 3 to 6 specific benefits, each passing Feynman and Ogilvy.
5. **Comparison:** concrete differences, numbers over adjectives.
6. **For who:** specific people and what each gains.
7. **Final CTA:** restate the big idea, one clear next step, urgency without manipulation.

**3-second test:** a visitor understands the value from visuals alone in 3 seconds.

## Steps

1. Reuse: find existing pages, sections and components in `{{ui_dir}}` and match them.
2. Sketch the hero visual and each section's focal visual.
3. Write 10 headlines. Test each against Feynman and Ogilvy.
4. Build the explanation stack and proof hierarchy.
5. Build sections top-down, in the project's look: {{look}}.
6. Add entrance and hover motion, respecting reduced motion.
7. Run the checklist.

## Checklist

- [ ] Every section has a visual focal point; no section is over 60% text
- [ ] Hero shows the main event or the transformation
- [ ] The headline could not be pasted onto a competitor's page
- [ ] Every claim is true and specific; no invented proof
- [ ] No jargon a 12-year-old couldn't follow
- [ ] One clear CTA per screen
- [ ] Nothing here breaks: {{must_not}}
- [ ] Passes the 3-second test at 375px wide

## Anti-patterns

- **Rams rejects:** walls of text, flat lifeless sections, generic stock imagery, everything the same size.
- **Feynman rejects:** jargon as explanation, "powered by AI" with no mechanism, complexity to seem impressive.
- **Ogilvy rejects:** swappable headlines, adjectives doing the work of facts, copy that informs but doesn't sell.

## Verify

Run `{{verify}}`, then open the page and read it top to bottom on a phone-width viewport.
