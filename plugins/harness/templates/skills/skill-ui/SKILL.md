---
name: skill-ui
description: Design and build interface components, pages and layouts for {{project}}, in its own look, with a signature visual moment and no generic AI look. Use when the user wants to design, redesign or build UI, a page, a layout, a component, a mockup or a landing page.
---
<!-- harness-template: skill-ui v3. Edit freely; this copy belongs to {{project}}. -->

# User Interface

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

If a row says "fill in", ask Ian before designing. A UI built on a guessed look gets thrown away.

**`DESIGN.md` at the repo root decides the look**: palette, type, density, motion character, named rules, approved pieces. Ian's projects range from extreme minimal to rich and immersive, so never carry another project's look in. Read it first. If it is missing, write it once the look is settled.

---

## Ian's constants (every project)

These held across all his projects. Project-specific taste lives in `DESIGN.md`, not here.

1. **No cliché copy.** No generic taglines, filler subtext, "Unlock / Seamless / Revolutionize", fake stats, invented urgency. Every line says something specific to this product, or goes. Use the client's real words where they exist.
2. **No em dashes** in visible copy.
3. **No placeholder-looking text.** Grey "simulated activity" lists, lorem-like rows and blank-state filler read as boring and ugly. Use real content, or design the empty state.
4. **A signature moment, not a template.** Every project gets at least one advanced, non-basic visual: a shader, WebGL or canvas scene, cursor-reactive effect, scroll-driven drawing, or an object that behaves (a 3D clock that rings, a thread that unwinds). Pick from the toolbox below. It must belong to its section: a footer still reads as a footer, and a simulation must not look pasted on.
5. **Its own identity.** It must not look like another of Ian's projects. Same moves, new idea.
6. **Brand truth.** Only colours from the brand and close neighbours. Real logo files, never a recreated logo or the name in a default font. Sharp images. Real platform replicas when imitating TikTok, Reels or Shorts.
7. **Phone is real.** No horizontal scroll, nothing congested, menus that animate cleanly. Check 375px every time.
8. **Readable and kind.** WCAG AA, status never colour alone, `prefers-reduced-motion` honoured, effects paused off screen.

## Banned defaults (the AI look)

Purple-blue gradients. Glass and neon unless `DESIGN.md` asks for them. Inter, Roboto or Arial as the display face. Identical three-card feature grids. Centered hero + subtitle + two buttons. Emoji icons. Decorative dots and badges. Gradient text everywhere. Numbered slide dots on posts. Motion with no job.

If Impeccable, Emil Kowalski's design-eng skill or another anti-slop skill is installed, use it for the critique pass.

## Approvals and options

- **Approved pieces:** when Ian approves something ("perfect, lock that in"), add it under `## Approved` in `DESIGN.md` with the date and his words. Do not restyle an approved piece on your own. If Ian asks for a change, make it: his latest word wins. Update the entry (or mark it retired) so the file stays true.
- **Options:** when the look is unsettled or the change is big, *offer* to mock up two or three directions. Do not do it by default. For a clear request, build it.
- **Calibrate:** when Ian says "more X", move one step, not five. Keep his colours unless he says otherwise.

---

## Toolbox: advanced moves, by job

Pick for the job and the look in `DESIGN.md`, not for novelty. One or two signature moves per page beats ten effects.

| Job | Move | Notes |
|---|---|---|
| Hero or full-bleed scene | three.js (vanilla, as his repos use), custom GLSL or TSL shaders | WebGPU renderer with WebGL fallback via TSL when it helps. Lazy-load, poster first, pause off screen, DPR ≤ 2. |
| Light 2D motion fields | Canvas 2D (warp streaks, particles, grain) | Cheaper than three.js; good for critical-path heroes. |
| Cursor-reactive | Shader uniforms or canvas reacting to pointer velocity (glitch, illumination, trails) | Calm at rest, alive on movement. Off on touch. |
| Scroll storytelling | CSS `animation-timeline: scroll()/view()` first; GSAP ScrollTrigger when choreography needs it | Never hijack the scrollbar. |
| Drawing lines and motifs | SVG stroke-dashoffset, scroll-linked | Threads, routes, signatures. |
| Page-to-page continuity | View Transitions (Astro `ClientRouter`, `transition:persist`) | Persist players and headers across pages. |
| Text | Split-text reveals (GSAP SplitText), MSDF text in WebGL, variable-font axis animation | Short headings only. |
| Smooth layout change | GSAP Flip or Motion `layout` | Grids, cards opening to full screen. |
| Interactive illustrations and characters | Rive (state machines), sprite sheets, Lottie for simple loops | Rive for mascots that react (walk, roar, wave). |
| 3D without code | Spline scene embed | Fine for mockups; check weight before shipping. |
| Micro-interactions | Springs (Motion), origin-aware popovers, press feedback | No animation on actions used 100+ times a day. |

Before adding a library, check `package.json`: reuse what the repo has (GSAP, Motion, Lenis, three).

---

## Step 0: Reuse before you draw

1. List what exists in `{{ui_dir}}`: components, tokens, motion helpers, scenes.
2. Read `DESIGN.md` and the tokens file. New values go into tokens, never raw hex in components.
3. Copy the nearest existing pattern before inventing one.

## Step 1: The hierarchy

The main event is **{{main_event}}**. It gets most of the visual weight and starts near the top. Supporting info never competes. Nav and brand stay small, quiet and reachable.

## Step 2: Build

1. Main-event container first, at real content volume.
2. Supporting info, then nav, then the signature moment.
3. Every interactive element has hover, focus-visible, active and disabled states.
4. Mobile, tablet and desktop are designed, not squeezed.
5. Heavy media and scenes lazy-load with reserved space, so nothing jumps.

{{#web}}
### Stack defaults

- **Sites, landing pages, portfolios:** Astro with React islands only where there is interaction. Hydrate with `client:visible` or `client:idle` unless it is above the fold and interactive.
- **App-like dashboards and studios:** React (Vite, or Astro with `client:only="react"`).
- **Fonts:** self-hosted variable fonts (`@fontsource-variable/*`), at most two families plus a mono.
- **Deploy previews:** Vercel. Send Ian the preview link.
{{/web}}

## Step 3: See it before you say done

Compiling is not done. Use the browser:

1. Open the changed page at **1440px** and **375px**. Screenshot both. For a visual change, keep before/after pairs (for example under `.impeccable/review/<topic>/`).
2. Check the screenshots yourself. Fix and re-shoot until all pass:
   - [ ] Main event leads; nothing competes without a reason
   - [ ] No banned default, no cliché line, no em dash, no placeholder-looking text
   - [ ] Matches `DESIGN.md`; approved pieces untouched; does not look like another project
   - [ ] Signature moment present, integrated, smooth, and off under reduced motion
   - [ ] Nothing cramped, clipped, overlapping or scrolling sideways at 375px
   - [ ] Keyboard reachable, visible focus, AA contrast
   - [ ] No console errors, no layout jump while loading
   - [ ] Nothing here breaks: {{must_not}}
3. Show Ian the screenshots with the change.

## Verify

Run `{{verify}}`, then Step 3. If the repo has a UI check (for example a no-raw-hex script), run it too.
