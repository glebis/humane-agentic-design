---
name: data-visualisation
description: Translate data into a defensible visual comparison for screen, paper or projection. Use when choosing a chart, plotting a dataset, explaining a measure or adapting a graphic across media. Triggers on data visualization, data visualisation, chart design, dataviz, plot this CSV, statistical graphic, визуализация данных, диаграмма, график.
handoffs:
  - to: art-direction
    when: the visual concept is open and competing treatments need comparison before rollout
  - to: editorial-design
    when: a figure needs placement, pacing or adaptation within a publication
  - to: design-tokens
    when: chart colours need measurement or system adoption
  - to: ux-writing
    when: labels, summary or alternative text need final wording
accepts:
  - from: art-direction
  - from: jtbd
  - from: editorial-design
---

# Data visualisation

**Announce at start:** "I'm using the humane:data-visualisation skill to choose and check the visual comparison."

Start with a question a reader can answer from the result. For exploration, leave
the outcome open. For explanation, reproduce the proposed claim before drawing.
If only a screenshot exists, distinguish visible marks from unverified values.
Use a table alone when the job is exact lookup and no pattern matters.

## Establish the comparison

- Record the source, version or retrieval date, row meaning, inclusion rule,
  units, time window and any weights. Check duplicate keys, gaps, suppression
  and incompatible definitions before joining or aggregating. Preserve raw
  values. Unknowns stay unknown. Label illustrative data.
- Specify the operation, including the reference for a percentage. Recompute
  from unrounded inputs where available. Test an alternative denominator or
  grouping when it could change the conclusion. Surface ties and limits of
  precision. Do not infer causation or significance from a visual separation.
- Choose one encoding that supports the operation. Name the reading error
  the closest alternative invites. For comparisons between panels, lock
  comparable scales or mark differences at each panel. Do not connect
  unordered categories or interpolate across missing observations silently.

## Separate the encoding from the treatment

For new visual concepts, give `art-direction` the reader question, verified
values, scope and invariants. Specify what can change. If a direction uses
a different representation, check its geometry afresh before comparing it.
An illustration may set a mood without encoding data. Make that distinction
legible. Remove texture, outlines and grid lines in a trial render. Restore
only what helps a reader locate, compare or distinguish values, or serves
an explicit expressive purpose without distorting the marks. Check whether
an attractive feature suggests an unsupported variable or false precision.

## Build and verify

Keep units, scope, keys and material caveats available without hover, motion
or colour alone. Provide an equivalent route to the answer, such as a short
summary and a structured table. Preserve a usable static state for interactive
work. For filters, reveal the active population and whether scales or ranks change.

When normalising shapes to a common outer size, show the original magnitudes
or gap beside each shape. Check that the normalisation cannot be mistaken for
a common physical scale.

Trace a minimum, maximum and consequential close pair from input through
transformation to rendered position and label. Test an exception if present.
Recompute the headline independently, including candidates outside the
displayed subset. For each medium, check the exported result at delivery size.
Distinguish calculated checks, inspected output and observed reader behaviour.

Return the requested figure or specification, its source and transformations,
the accessible reading, and a short record of checks and gaps. If saving,
resolve the project directory via setup's `artifact_path(name, "data-visualisation", project_dir=project)`.
Keep the editable mapping with the output. For a publication pass the data,
comparison, scale constraints, caption facts and caveats to editorial-design.
Respect explicit instructions, then these rules, the existing system and taste
in that order. Flag conflicts and qualify any unsupported interpretation.

## Quick Reference

| Need | Read |
| --- | --- |
| Select marks, handle exceptions or test a ranking | [Decisions and worked cases](references/decisions.md) |
