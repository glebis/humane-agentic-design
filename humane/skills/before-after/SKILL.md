---
name: before-after
description: State the felt transformation a product, lecture, or offer claims to create as a Before/After hypothesis grid, with every cell traced to corpus evidence or marked as having none. Chainable from humane:jtbd output; uses empathy mapping and first-person voice. Hands page and slide copy to humane:ux-writing and visual cards to humane:brand-illustrate. Use when the user wants to articulate the transformation their product creates, or chain a JTBD interview into a transformation claim. Triggers on before/after grid, transformation grid, "what's the transformation", transformation hypothesis, chain from JTBD.
handoffs:
  - to: jtbd
    when: the transformation claim has no evidence behind it in the corpus
  - to: ux-writing
    when: grid cells are about to become landing-page, slide, or messaging copy
  - to: brand-illustrate
    when: the user wants a visual card and a token set exists to render it under
  - to: design-tokens
    when: the user wants a visual card but no token set exists to render it under
accepts:
  - from: jtbd
  - from: walkthrough
  - from: respondent-panel
---

# Before/After Transformation Grid

**Announce at start:** "I'm using the humane:before-after skill to capture the felt transformation as a before/after grid."

Generate emotionally precise Before/After grids that capture the felt transformation a product, lecture, or service creates. Not feature lists — lived experience shifts.

## Every grid is a hypothesis

A grid states what the product *claims* to change in a person's experience.
It does not show that the change happens. Observed improvement needs separate
evidence: a walkthrough that went from blocked to completed, or post-release
reviews mined by `humane:jtbd`. The grid itself is never that evidence.

- **Title every grid "hypothesis".** Use `## Before/After hypothesis: <project>`,
  never "results" or "proof".
- **Trace every cell to a source.** A chained cell cites its `jtbd.json` field and
  quote id. A cell with no evidence behind it says `no evidence`.
- **Standalone grids are entirely unsourced.** Mark them `Source: the user's
  account (3-question interview), no corpus`, and offer `humane:jtbd` to ground them.
- **Never write past the source.** A somatic marker, number, or named tool appears
  only if the evidence or the user supplied it. An invented "my stomach drops" is
  fiction in the voice of a real customer.

## When to invoke

- "Build a before/after grid"
- "What's the transformation?"
- "Chain this JTBD into a before/after"
- "I need a landing page transformation section"
- After completing a `humane:jtbd` interview, as a natural next step

## Mode selection

| Mode | Input | Flow |
|------|-------|------|
| **Chained** (preferred) | Path to `<corpus_root>/<slug>/jtbd.json` | Auto-map → present draft → sharpen |
| **Standalone** | None | Quick interview (3 questions) → draft → sharpen |

`<corpus_root>` throughout is the `setup` setting of that name — default
`~/jtbd`, but read the configured value. Writing to the default when the user
has moved their corpus scatters the bundle across two roots.

---

## Chained Mode: JTBD → Grid

When a `jtbd.json` path is provided (or exists from the current session):

### Step 1: Auto-map dimensions

Extract dimensions from JTBD data using this mapping:

| JTBD field | Grid dimension |
|------------|---------------|
| `switch_forces.push` | Primary BEFORE state |
| `switch_forces.pull` | Primary AFTER state |
| `switch_forces.habit` | BEFORE — inertia/stuckness dimension |
| `switch_forces.anxiety` | BEFORE — fear dimension (flip to confidence in AFTER) |
| `problem.what_hurts` | BEFORE — pain dimension |
| `needs.functional[]` | AFTER — capability dimensions |
| `needs.emotional[]` | AFTER — feeling dimensions |
| `jtbd.outcome` | AFTER — north star |
| `jtbd.situation` | BEFORE — triggering context |

Generate 5-9 dimensions. Each dimension gets a short label (2-4 words).

### Step 2: Draft the grid with emotional depth

For each dimension, write BEFORE and AFTER cells using these techniques:

**First-person voice**: Always "I..." not "The user..."
- BEFORE: "I check my API dashboard with dread every morning"
- AFTER: "I glance at costs once a week, casually"

**Somatic markers**: Include body-level experience where natural
- BEFORE: "My stomach drops when I see 'service unavailable'"
- AFTER: "I shrug — the fallback kicks in, I keep working"

**Behavioral evidence**: What they actually DO, not just feel
- BEFORE: "I google alternatives at 2am but never install anything"
- AFTER: "I have three providers configured and tested"

**Inner monologue**: What they'd say out loud
- BEFORE: "What if they ban my country next week?"
- AFTER: "Even if they do, I'm covered"

**Valence is the user's rating, never yours.** Do not score imagined states yourself. A -3…+3 number on a state nobody measured is invented precision. If the user wants intensity marked, ask them to rate each row. Record their number with `"rated_by": "user"`, and leave `valence` as `null` otherwise.

### Step 3: Present and sharpen

Present the draft grid as a markdown table. Then ask targeted questions to increase emotional precision:

- "For [dimension X] — what does this feel like in the body? Chest tight? Shoulders up?"
- "In the BEFORE state of [dimension Y] — what would you literally say to a friend over coffee?"
- "Is the AFTER for [dimension Z] relief (absence of pain) or genuine excitement (presence of new energy)?"
- "Which of these dimensions hits hardest? Which feels lukewarm?"

Apply edits. Remove lukewarm dimensions. Sharpen the strongest ones with detail from the evidence or the user's answers. Never make a row more intense than its source supports.

### Step 4: Polish pass — Emotion Modulation

Review the completed grid through these lenses:

**Contrast ratio**: Each row should have clear negative→positive movement. If both cells feel neutral, either sharpen or cut.

**Specificity gradient**: At least 3 dimensions should include a specific named thing (a tool, a moment, a number, a sensation). Generic grids don't land.

**Empathy mapping check**: Across the full grid, verify coverage of:
- Think (beliefs, mental models)
- Feel (emotions, physical sensations)
- Do (behaviors, actions)
- Say (inner monologue, things they'd tell others)

If any quadrant is missing across all dimensions, add one dimension that covers it.

**Temporal variety**: Mix immediate states ("right now I feel..."), habitual states ("every Monday I..."), and identity states ("I am the kind of person who...").

---

## Standalone Mode

When no JTBD input exists:

### Quick interview (3 questions, one at a time)

1. "Who is transforming, and what's the situation they're stuck in?"
2. "What's painful about today — what do they feel, do, and say?"
3. "After your thing works — what's different? Not features. How does Tuesday morning feel different from before?"

Then proceed to Step 2 (Draft) using the interview answers as dimension seeds.

---

## Output format

### Markdown table (always produced)

```markdown
## Before/After hypothesis: [Project Name]

| Dimension | BEFORE | AFTER | Source |
|-----------|--------|-------|--------|
| **Label** | First-person felt state | First-person felt state | `switch_forces.push` · q3 — or `no evidence` |
```

### JSON structure (produced on request or when saving to `<corpus_root>/<slug>/`)

```json
{
  "project": "slug",
  "dimensions": [
    {
      "label": "Provider dependency",
      "before": {
        "state": "I check my API dashboard with dread...",
        "valence": null,
        "quadrant": "feel",
        "somatic": "chest tightness",
        "source": "switch_forces.push · q3"
      },
      "after": {
        "state": "I glance at costs once a week, casually",
        "valence": null,
        "quadrant": "do",
        "somatic": null,
        "source": "no evidence"
      }
    }
  ],
  "status": "hypothesis",
  "source_jtbd": "~/jtbd/crisis-survival-mode/jtbd.json",
  "sharpening_notes": ["removed 'mental model' dimension — too abstract"]
}
```

### ASCII table (terminal-friendly output)

Always produce a clean ASCII table alongside markdown. Useful for pasting into slides, terminals, social posts:

```
┌─────────────────────┬──────────────────────────────────┬──────────────────────────────────┐
│ DIMENSION           │ BEFORE                           │ AFTER                            │
├─────────────────────┼──────────────────────────────────┼──────────────────────────────────┤
│ Provider dependency │ "What if they ban my country     │ "Even if they do, I'm covered"   │
│                     │  next week?"                     │                                  │
├─────────────────────┼──────────────────────────────────┼──────────────────────────────────┤
│ Cost awareness      │ I pay $15/M tokens for tasks     │ I route 80% of work to $0.10/M   │
│                     │ that need $0.10/M                │ models — same quality             │
└─────────────────────┴──────────────────────────────────┴──────────────────────────────────┘
```

Column widths auto-fit content. Max 34 chars per cell, wrap with indentation.

### Save location

When chained from JTBD: save as `<corpus_root>/<slug>/before-after.json` and `<corpus_root>/<slug>/before-after.md` alongside the existing bundle.

When standalone: save to `<corpus_root>/<slug>/` (ask user for slug if not obvious).

---

## Visual card

This skill does not generate images or choose colors. If the user wants a
visual card and a token set exists, hand off to `humane:brand-illustrate`. Pass
the 4–5 rows with the strongest evidence, the shortest quote from each cell, and
an icon concept per row (for example, padlock to open door for lock-in, fog to
map for a knowledge gap). The palette, type, and image backend come from the
tokens and the `image_backend` setting, not from this skill. With no token set,
say a card needs one, and offer `humane:design-tokens` first.

---

## Downstream use

The grid is raw material, not shipped copy. Each row is a candidate for:
- **Landing pages, slides, messaging angles** — the cells are drafts in a
  customer's voice. Hand them to `humane:ux-writing`, which owns every string
  that ships, with each row's source attached. A row marked `no evidence` goes
  over with that label.
- **Visual cards** — through `humane:brand-illustrate`, as above.
- **Sales conversations** — "Right now you're [BEFORE]. After this, you'll
  [AFTER]." This still stands on the evidence column.

After completing the grid, ask: "Hand these rows to ux-writing for page or
slide copy, make a visual card, or keep the grid as a hypothesis for now?"

---

## Anti-patterns to avoid

- Generic language ("better," "improved," "enhanced") — always specific
- Feature descriptions disguised as states ("Has access to local models" → rewrite as felt experience)
- Symmetric pairs that are just negation ("Doesn't have X" / "Has X") — each side needs its own texture
- More than 9 dimensions — cut the weakest, don't dilute
- All dimensions at the same emotional intensity — vary the drama

## Tone

Direct and evocative, never more than the evidence. The grid should make someone reading it think "that's exactly how I feel right now" (BEFORE) and "I want that" (AFTER). The source column should tell them whether a real person said so.
