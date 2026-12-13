---
name: art-direction
description: Critique an existing design, extract repeatable principles and working examples from references, or develop the visual language of an interface. Use when a designer wants specific improvements, reference-based rules, tokens and code, or a screen needs a distinctive composition, purposeful colour, or competing visual directions, including a finished UI with no tokens. Triggers on art director critique, critique this design, visual critique, extract design principles, turn references into rules and code, разбор дизайна, извлеки принципы из референсов, interface art direction, make this feel designed, bring back colour, explore visual directions, стиль интерфейса, верни цвет.
handoffs:
  - to: design-tokens
    when: a direction needs measured colour pairs or promotion to the shared system
  - to: review
    when: the implemented direction is ready for independent usability review
  - to: design-frameworks
    when: a chosen treatment must fit a specific component system
accepts:
  - from: prototype
  - from: review
  - from: jtbd
---

# Art direction for interfaces

**Announce at start:** "I'm using the humane:art-direction skill to give this interface a visual direction."

Work on the requested screen at actual size. Keep the task, content and behaviour
fixed unless redesigning them is in scope. Identity exploration belongs to
`brandkit`, structural questions to `prototype`, and typeface selection to
`type-specimen`. No companion or image generator is required.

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
baseline for comparison.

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

## Quick Reference

| Need | Read |
| --- | --- |
| Diagnose a design and prioritise improvements | [Visual critique](references/critique.md) |
| Turn examples into principles, rules, tokens and code | [Reference extraction](references/extract.md) |
| See the method and try a worked comparison | [Skill overview](assets/overview.html) |
| Source examples, broaden a repetitive set or explain how a reference shaped the screen | [Finding references](references/finding-references.md) |

## Compose in context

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

Look at the render on a wide and narrow screen when possible. Start with
the initial viewport. What draws attention before the actual work? Try the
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
