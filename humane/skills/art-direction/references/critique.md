# Visual critique

> Critique this mobile programme. I need people to spot the next workshop.
> Keep the identity. What would you change first?

Inspect the supplied screenshot, file, page or render. Identify the version,
viewport, state and intended first read. Use the stated brief or label your
inference. If the design is inaccessible, request a viewable copy. With
source alone, cite declared styles and qualify predicted visual effects.
Never invent a rendered result.

Start with a short art director's note. Describe where your eye goes first,
where it goes next and how that compares with the intended sequence.
Identify a specific strength to protect and why. Name the highest-leverage
change, if any. This is one evaluator's reading. Claims about actual audience
behaviour require evidence.

Trace competing emphasis through scale, alignment, spacing, crop, colour,
type and repetition. Ask which choice gives this design character and which
choice gets in the way. Compare states or sizes only when supplied or
inspected. Respect deliberate tension and brand constraints. Separate a
taste alternative from a defect. Route broader audits to `review` and
colour measurement to `design-tokens`.

Always run the [spacing and balance](spacing-and-balance.md) pass: holes,
starting lines, grouping, rhythm, margins, padding, balance and edges. Work
through the whole piece, section by section. In Verification, name the sections
and widths inspected, including when the pass finds nothing.

At every inspected target size, check minimum labels, dates, digits and
caption size, outer margins and the tightest meaningful gaps. Measure where
possible; without the target render, label these checks unverified. Inspect
symmetry with the balance check in `art-direction`. Treat symmetry as a
defect only when it demonstrably impairs hierarchy or reading. Identify the elements sharing an axis or mirroring one another,
the resulting cost to emphasis, movement or character, and one specific
change to test. Recheck the intended first read after that move. Use Major
when emphasis goes astray and Minor when the loss is local. For example,
a centred title, centred portrait and centred caption can turn a poster
about speed into a static stack. Keep the portrait and pull the caption
to the trailing edge. A centred face alone proves nothing about the page.
When symmetry is doing useful work, explain why it survived the check.

Finish with the [shared review contract](../../../AGENTS.md#the-shared-review-contract).
Order findings by consequence for the brief. Use Block for an observed
obstruction to the intended task, Major for misdirected attention and Minor
for local friction. In After, prescribe a concrete edit. In Why, explain the
effect and trade-off. Give a recheck for the first change in Verification.
Use Approve when no actionable issue is visible within the inspected scope.
With no inspectable evidence defer judgment. Leave the original intact.

## Deliver an annotated critique when requested

Keep the original intact. Make a separate annotated proof (e.g. self-contained
HTML with SVG overlay, or flattened PNG plus accessible notes). Identify the
version and viewport. Use a short numbered callout for each distinct affected
region; use a single finding for repeated instances of the same cause and label
multiple regions with the same finding ID. Position the numbered marker outside
important labels; keep explanatory text off the image. Link or key each mark
to an observation, severity, one concrete change and a pass condition. Identify
taste alternatives and tests lacking evidence instead of marking them as defects.

For an applied iteration show the matched old and new proofs at the same size
and state what stayed fixed. Document what to keep, the first recommended
change, what rechecks passed, and the decision: ready within inspected scope,
revise, or not verified. Do not equate render QA with a reader test. If the
request is critique-only, the before/after is a proposal unless asked to
apply it, and does not change the source.

## Example finding

For the Original state of the [programme study](../assets/overview.html),
assume the next start time is the deciding detail.

| Severity | Location | Before | After | Why |
| --- | --- | --- | --- | --- |
| Major | Programme, all three rows | Bold titles lead and start times follow titles of different lengths | Move the times to one leading column with tabular digits, keeping titles in reading order beside them | The eye can follow a single edge to compare starts. Long titles get less room. |

Keep the unbroken row dividers so the time still belongs to the right title.
Recheck with a wrapping title and the longest local time format. A still
image alone leaves focus, scrolling and other widths **Not verified**.
