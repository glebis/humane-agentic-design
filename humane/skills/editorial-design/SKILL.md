---
name: editorial-design
description: Compose a publication from real content across pages, spreads, posters, slides and responsive articles. Use when the open question is hierarchy, pacing, reading order or adaptation of a publication to another medium. Triggers on editorial layout, report design, publication design, handout, poster layout, magazine spread, slide composition, вёрстка издания, плакат, разворот, макет отчёта.
handoffs:
  - to: art-direction
    when: the visual concept is open and competing treatments need comparison before rollout
  - to: data-visualisation
    when: the reader needs a new quantitative comparison or a change to figure encoding
  - to: typography
    when: settled English or Russian text needs mechanical cleanup
  - to: ux-writing
    when: the publication needs wording changes
  - to: design-tokens
    when: colours need measurement or repeated values need adoption
accepts:
  - from: art-direction
  - from: jtbd
  - from: data-visualisation
---

# Editorial design

**Announce at start:** "I'm using the humane:editorial-design skill to compose the reading sequence for each medium."

Use for publications, including a single sheet. Interface component layout
belongs to layout-rules. Preserve supplied wording, credits and facts unless
editing is in scope. Respect explicit instructions, then these rules, existing
design system and taste. Make conflicts visible.

## Plan before fitting

1. Name the reader, setting, available attention and what they should be able
   to find or recall. Establish final dimensions, orientation, viewing distance,
   page budget and whether pages face each other or circulate separately.
   Label assumptions. Ask only when the missing constraint changes the work.
2. Inventory real content by role. Mark the entry point, evidence, qualifications,
   captions, credits and navigation. Mark what travels together and what can
   move to another page. Put any qualification that changes the headline
   where a skimming reader will encounter it.
3. Sketch the sequence in words or thumbnails. Give each page or frame a
   job and an exit into the next. For one surface, distinguish the first
   glance from close reading. Preserve the argument when interaction disappears.

## Establish the direction

For a new visual language, explore with `art-direction` before multiplying
layouts. Use a representative surface with real material and keep an existing
approved direction when supplied. Separate the choice of visual concept from
the choice of page sequence. Record what the selected idea needs to retain
when the medium changes.

For each adaptation, identify one affordance to exploit and one dependency
to remove. A spread can reveal an answer across a turn, a poster can reward
a closer look, and a projected frame can pace a spoken explanation. Try the
reading order at that distance and pace. If simple resizing works, explain
which reading conditions stayed the same.

## Compose and proof

Set representative body copy at the intended viewing size first. Use its
measure and leading to derive columns, gutters and spacing. Align recurring
elements across pages. Break the grid where the content needs emphasis.
Fit the longest heading, densest table and smallest credit early. Reflow or
renegotiate cuts before shrinking the entire page.

Keep captions with their figures, headings with opening lines and repeated
table headers with continued rows. Check both single pages and spreads.
Inspect the exported file for clipping, substitutions, stranded lines,
broken references, missing content and misleading reading order. Test an
independent page or narrow reading order when applicable. Return quantitative
changes to data-visualisation so a crop cannot silently change the comparison.

Deliver the requested layouts and editable source where feasible. State what
moved or was omitted, how the reader reaches it, what was checked, and what
still needs a device, audience or physical proof. A rendered PDF alone
cannot establish press readiness. For saved work use setup's project-aware
`artifact_path(name, "editorial-design", project_dir=project)`.

## Quick Reference

| Need | Read |
| --- | --- |
| Recompose for a particular medium or resolve overflow | [Page and medium decisions](references/media.md) |
