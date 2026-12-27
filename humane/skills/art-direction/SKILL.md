---
name: art-direction
description: Critique an existing design, extract repeatable principles and working examples from references, or develop the visual language of an interface, figure or publication. Use when a designer wants specific improvements, reference-based rules, tokens and code, or a screen needs a distinctive composition, purposeful colour, or competing visual directions, including a finished UI with no tokens. Triggers on publication art direction, compare editorial concepts, art director critique, critique this design, visual critique, check spacing and balance, margins and padding, too much empty space, extract design principles, turn references into rules and code, разбор дизайна, извлеки принципы из референсов, interface art direction, make this feel designed, bring back colour, explore visual directions, interactive reference board, colour variations, save and compare palettes, color wheel, palette from image or brand tokens, стиль интерфейса, выбор референсов, верни цвет.
handoffs:
  - to: data-visualisation
    when: a proposed treatment changes a quantitative encoding or needs a fidelity check
  - to: photo-direction
    when: a direction needs a photographic role, sourcing or shoot brief, or treatment of existing frames
  - to: editorial-design
    when: a chosen concept needs pagination or adaptation to publication formats
  - to: design-tokens
    when: a direction needs measured colour pairs or promotion to the shared system
  - to: review
    when: the implemented direction is ready for independent usability review
  - to: design-frameworks
    when: a chosen treatment must fit a specific component system
accepts:
  - from: photo-direction
  - from: data-visualisation
  - from: editorial-design
  - from: prototype
  - from: review
  - from: jtbd
---

# Art direction for interfaces and publications

**Announce at start:** "I'm using the humane:art-direction skill to explore the visual direction of this work."

Work on the requested screen, figure or page at its intended size. Keep the task, content and behaviour
fixed unless redesigning them is in scope. Identity exploration belongs to
`brandkit`, structural questions to `prototype`, and typeface selection to
`type-specimen`. For wider font sourcing or controlled typography iterations, use
[Typeface sourcing and iterations](references/type-iterations.md). No companion or
image generator is required.

## Define rights and budget first

Before a new direction or a production shortlist, establish the project's
intended license and what it applies to, the release formats and audience, and
the asset budget. See [Rights and budget](references/similarity-and-rights.md).
Do not conflate an open-source code license with whether third-party fonts or
artwork may ship in the project. If the choice is pending, continue with
reference-only cards and no-cost options whose rights have been checked;
flag the decision before adopting assets or committing spend.

## Choose the task

Treat **critique** and **extract** as natural-language modes. The same image
can be the design under review or a reference to learn from. Use the user's
verbs to tell which. Clarify only if the distinction changes the deliverable.

- **Critique** an existing design. Follow [Visual critique](references/critique.md)
  and stop after recommendations unless asked to apply them.
- **Extract** a technique. Follow [Reference extraction](references/extract.md)
  and deliver a reusable example even without a target product.
- **Compose** a treatment, explore alternatives or study colour using the
  sections below. Only this path changes the target when requested.

For a combined brief, critique the original first, extract only relevant
techniques, then connect each proposed change to its finding. Preserve the
baseline for comparison. Skip the board unless the user wants exploration.

## Find a reason for the treatment

- Name the person, the decision they face and the thing their eye should
  reach first. Find a characteristic detail in this material. In a booking
  calendar the gaps between reservations may deserve more presence than
  the reservations themselves.
- Inspect the existing product, its system and supplied references. For each
  reference used, identify one observable relationship to borrow and one
  reason to depart from it. A tightly set railway timetable might suggest
  aligning departure digits while its tiny footnotes would fail on a phone.
  Without references, work from the content and label assumptions. If the
  user wants a wider range, use the quick reference below.
- State the idea in one sentence that predicts a visible choice. Replace
  adjectives like “premium” with a decision about space, scale or material.

## Decide what the photograph needs to do

For photo-led briefs, start with the image's job: portrait, documentary evidence, product detail, quiet background or texture, or experiment. Use [Photo direction](../photo-direction/SKILL.md) for a shortlist, brief, crop or treatment. The shared board is the selection checkpoint; do not make a second board unless the photography needs its own decision.

## Reference board before new directions

For reference-led exploration, show the editable [reference board](references/board.md)
first, before rendering design directions. Put one transferable device, one thing
to leave behind, and the original source on each card. Ask the person to keep,
exclude or replace references and to say which principle they want to explore.
Wait for this decision unless they explicitly delegate it. Open or silence is
not an endorsement. Remove rejected references and their derivatives; preserve
kept references and notes. If nothing is kept and selection was not delegated,
offer a revised board, not mockups. Generate directions only from the accepted
principles and credit the source by option. For a critique-only task, skip the
new-directions sequence.

## Compare visual concepts

When the concept is open for a series, use one representative piece before
rolling out the set. Hold the reader question, facts, qualifications and
canvas constant. Try genuinely different routes into the material, such as
inspection of evidence, a typographic surprise or a single visual metaphor.
Keep the sequence of attention distinct even at thumbnail size. Honour
a request for one treatment or a settled visual system.

For each recurring device, ask what would be lost if it disappeared.
Check rules, repeated frames, stripes and motifs across the whole piece.
Where several devices express the same grouping, try spacing alone. Retain
expressive repetition when its rhythm or association is worth the attention.
Check that a motif cannot be mistaken for a measured quantity.

Inspect two questions separately. What is visually distinctive, where does
the eye stall, and what should change? Can the intended claim still be read
accurately? Cite visible evidence for the first and return numerical checks
to `data-visualisation`. Neither result establishes the other. Present equal-size
proofs together with a cost for each. When the user requests a selection
checkpoint, stop there and preserve every option for the next round.

## Iterate without losing the direction

Name up to three observable anchors before adapting an accepted direction:
what must lead, what makes this series recognizable, and what must stay
accurate. Give a concrete pass condition for each and say what may flex
(e.g. crop, column count, label placement). For a comparison, preserve the
baseline and change one parameter per round; report what improved and what
worsened. When a format forces linked changes, list them and don't attribute
the result to one variable. Check the anchors on a second real piece with
different content, and at the tightest requested format, before claiming the
system scales.

## Choose together

For colour variations on an existing composition, go straight to
[Colour studies](references/colours.md). Hold the layout fixed and let the
user try palettes on the artwork. Accept a brand or design token, image,
page capture or other visual reference as a colour source. Detect the
artwork colours by default. Keep locked colours fixed across variations
and previews. Use Match all libraries for an original and one preview
per available palette. Use Match nearest to compare the original with the closest
library colours before applying. Use Save variation and Compare for named iterations. Edit a copy
to branch from any saved version. Ask for explicit values only when detection misses a colour
and the editable source cannot supply it.

For interactive composition exploration, use the [local board](references/board.md) and its reference-first checkpoint.
Let the user inspect and change the references before composing alternatives.
Show which sources shaped each option. When timing matters, use the board’s
synchronised live previews and verify the reduced-motion state. Treat a favourite as a starting point.
Return with the user's requested changes and the previous version for comparison.
Only an explicit final choice closes the loop. If the board cannot run, use
the same rounds with visible images in conversation. Skip this loop for a
single finished result unless the user asks for it.

## Quick Reference

| Need | Read |
| --- | --- |
| Diagnose a design and prioritise improvements | [Visual critique](references/critique.md) |
| Check spacing, balance, margins, padding and empty areas | [Spacing and balance](references/spacing-and-balance.md) |
| Set a brief-specific review rubric and run optional perception probes | [Perception and design review](references/perception-review.md) |
| Check resemblance and asset provenance before release | [Similarity and asset rights](references/similarity-and-rights.md) |
| Look beyond Google Fonts and compare typography in controlled rounds | [Typeface sourcing and iterations](references/type-iterations.md) |
| Turn examples into principles, rules, tokens and code | [Reference extraction](references/extract.md) |
| See the method and try a worked comparison | [Skill overview](assets/overview.html) |
| Try opposites, warm or cool colours, or drag a triad on the actual artwork | [Colour studies](references/colours.md) |
| Run the interactive comparison, collect pasted images or resume a session | [Interactive board](references/board.md) |
| Source examples, broaden a repetitive set or explain how a reference shaped the screen | [Finding references](references/finding-references.md) |

## Compose in context

Check symmetry at the scale of the whole composition. Trace the axes of
the headline, subject and supporting material. When they all sit on one
centre line, or equal left and right masses keep cancelling each other,
ask what that stillness contributes. Prefer unequal space and a clear
counterweight when symmetry has no job. Try shifting one mass to a grid
edge, varying the crop or leaving one interval conspicuously open.
Preserve the alignment that makes the work readable. A symmetric subject
can sit inside an asymmetric composition. Keep symmetry when the brief,
comparison task or intended effect calls for it.

Preserve established tokens, including colours on states. A missing token file
says nothing about whether the UI should have colour. Look for an existing
palette in the actual components before proposing one. For an unconstrained
finished screen, give colour a job where it helps the reader find, compare
or act. Check what remains visible at rest, before hover, errors or focus.
Keep state meaning legible through text, shape or position as well. Honour
intentional monochrome, including focus and feedback. If choosing a neutral
direction yourself, explain what it buys and how hierarchy survives.

Use provisional, screen-local styles for new treatments. Keep them out of the
shared system until a direction is selected. `design-tokens` owns formal token
authorship, colour measurement and remediation. A local study can proceed
without a token file. Report unmeasured contrast honestly.

For one requested result, deliver one resolved treatment. When exploring,
show two or three full-size alternatives on the same content and state.
Vary a consequential relationship such as the reading path, density, or
how space is allocated between tools and results. Name each treatment by
its idea and give its cost. If the alternatives collapse into the same
layout when desaturated, revisit the composition unless colour is the
specific question. An installed `variant` tool can host the comparison.

## Inspect and refine

For a fixed composition, inspect the whole piece and final-size details. For responsive work, look at the render on a wide and narrow screen when possible. Start with
the initial viewport. What draws attention before the actual work? Then run the
[spacing and balance](references/spacing-and-balance.md) pass on every section. Try the
longest realistic label and a changed state. For a landing page, check the
sequence from promise to evidence to action, including where a crop or
mobile reorder separates them. For a tool, check whether controls displace
the first useful result. Correct the most distracting mismatch and look
again. Follow `walkthrough` for driven task checks. If no render is available,
say what remains unverified and still deliver the requested source.

Hand back the screen, the deciding trade-off and any provisional choices.
A personal preference stays a preference. An agent's vote cannot establish
a user preference. Record a selected direction's rationale with
`design-tokens` when adopting it into the system.
