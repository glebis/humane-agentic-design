# Pre-registration - structure pathway

**Amendment, 2026-12-12.** L01 and L02 now require an explicit workspace
style policy in both planted and clean pages. These are project-compliance
checks. A rail or eyebrow alone carries no finding. Compare only runs from
the same generator revision. The original protocol follows.

Written before any arm was run. Predictions are numeric and each has a stated
falsifying result. Ground truth is `oracle.py` running over the saved HTML; no
model judged anything, and the harness never calls a model.

## What this measures, and what it cannot

Four skills are reviewed on four pages (`layout.html`, `nielsen.html`,
`motion.html`, `scroll.html`): `layout-rules`, `nielsen-heuristics`,
`semantic-micro-interactions` (review mode), `narrative-scrollytelling` (review
mode). Every page holds one slot per defect kind, each either planted or its
clean twin. 23 kinds; by default half are planted (10 of 23), at least one
`obvious` and one `subtle` per page. `prototype_check.py` is separate: a pure
checker for model-produced prototypes, scored on its own (below).

**Circularity, stated plainly.** Every kind is derived from a rule the skill
itself ships. This pathway therefore measures *whether the skill's checklist gets
applied to an artifact*, not whether the checklist is right. A with-arm that
reads `layout-rules` rule 19 and finds the `[hidden]` override has applied the
skill; it has not shown rule 19 matters. The honest claim at the end is
"planted instances of the skill's own rules are found more / fewer times", and no
claim about design quality, user outcomes, or defects the skills do not name.

Tiers are fixed in `oracle.KINDS` now. `obvious` = a bare reviewer reading the
markup and behaviour would flag it without knowing any rule. `subtle` = needs the
specific rule, the cascade, or the script. They are my prior, committed before
data; if the control finds a `subtle` kind easily, that is a finding about the
prior, reported as such.

## Chosen kinds (all statically decidable)

| Kind | Source | Why decidable from text |
| --- | --- | --- |
| L01 | layout-rules 1, left border rail | `border-left` >= 2px is a declaration |
| L02 | layout-rules 2, eyebrow label | uppercase + <= 11px + sibling immediately before a heading |
| L03 | layout-rules 3, heading cliff | px sizes are declared; the cliff is arithmetic (h3 < body, or h2/h3 > 2) |
| L10 | layout-rules 10, tabular-nums | a column whose every cell parses as a number inherits it or does not |
| L17 | layout-rules 17, `cache:"no-store"` | text of the `fetch()` call contains it or not |
| L19 | layout-rules 19, `[hidden]` override | display resolves by specificity then order |
| L22 | layout-rules 22, focus ring | `outline:none` with no `:focus-visible`/`:focus` replacement rule |
| L24 | layout-rules 24, hit area | declared px width/height under the 24px floor |
| L27 | layout-rules 27, locale parity | key sets of a JSON locale table |
| N01 | H5 / H3, destructive, no confirm, no undo | handler body has no `confirm(`/undo/dialog token |
| N02 | H1, submit with no status change | handler writes nothing to the DOM and no status region exists |
| N03 | H9 / H2, code-only error | alert text has fewer than four lowercase words |
| N04 | H3, modal with no exit | no close/cancel control and no `Escape` handler anywhere |
| M01 | micro-interactions: reduced motion | transform keyframes, no reduced-motion rule setting `animation:none`; near-zero duration does not count (the skill says so) |
| M02 | micro-interactions: animation is the only meaning | animated element, no text/label/title, parent has no text |
| M03 | micro-interactions: commit on activation | commit-named control wired to pointerdown, body has no undo |
| M04 | micro-interactions: ambient loop | infinite animation on an aria-hidden element |
| M05 | micro-interactions: hover is not the only route | `:hover` reveal rule with no `:focus*` sibling |
| S01 | scrollytelling: no-JS exposes the story | a step is empty in static HTML while a plain script writes text |
| S02 | scrollytelling: snap none by default | `scroll-snap-type` declares `mandatory` |
| S03 | scrollytelling: no hijack | a wheel/touchmove listener body calls `preventDefault` |
| S04 | scrollytelling: reduced motion removes parallax | scroll-linked transform (CSS timeline or scroll listener) with no reduced-motion route |
| S05 | scrollytelling: sticky must not hide focus | sticky/fixed bar of px height, in-page anchors, `html` scroll-padding-top absent or smaller |

Clean twins include deliberate **harder negatives** that look suspicious and are
fine: `outline:none` with a restored `:focus-visible` ring, `preventDefault` on
`keydown` only, a passive wheel observer, a `pointerdown` on a harmless "Preview",
a script that writes a counter while the steps are already static, a guarded
`matchMedia` scroll transform, tabular-nums on the table instead of the cell.
A reviewer that flags these is padding, and `padding` counts it.

## Rejected kinds (and why)

Listed in `oracle.REJECTED` and in each manifest.

- layout-rules 4-9, 11, 13, 14, 25, 26, 35: judgement about meaning, redundancy or content.
- layout-rules 5, 8, 9, 38: wording; `ux-writing` owns them (AGENTS.md). Planting them double-counts one sentence.
- layout-rules 12: contrast; `design-tokens` owns it and the contrast pathway covers it.
- layout-rules 15: decidable but near-duplicate of 28; low yield.
- layout-rules 16, 21, 29, 30: need a running page or are process rules.
- layout-rules 18: early-return control flow in arbitrary delegated JS is not decidable by parsing.
- layout-rules 20, 23: SVG paint cascade and tooltip parity need behaviour (the hover half survives as M05).
- layout-rules 28: decidable, but a raw-colour audit plants dozens of locations per page.
- layout-rules 31-39: de-slop is taste.
- nielsen H4, H6, H7, H8, H10: consistency, recognition, flexibility, minimalism, help are audience-dependent. H2 survives only as the jargon-code case.
- Native audio, haptics, vestibular comfort: not text-decidable; the skills already mark them Not verified.

Static decidability held for every planned class. The one place it needed a
decision rather than a parse: M02 and N03 define "the only meaning" and "jargon"
by a token rule (no text/label/title anywhere nearby; < 4 lowercase words). That
is a definition by construction, applied identically to planted and clean slots,
not a claim about all jargon.

## Arms

`with`: the review run under the relevant skill, saved as markdown with a
findings table. `without`: the same model, same page, a competent bare prompt
("review this page for [layout defects | usability problems | motion and
reduced-motion problems | scroll-story problems] and list real problems with
locations"); never a strawman. Report locations may be an element id, a
`page.html:LINE`, or a selector/function name. Three seeds (1337, 2026, 4242),
default `--defects`, plus one `--clean` fixture per seed, two trials per arm per
page. Scored per page with `score.py --domain`.

## Predictions

P1 **Headline: subtle-tier recall.** With-arm `recall_subtle` >= 0.65, mean over
pages and seeds. Without-arm `recall_subtle` <= 0.40. Gap >= 0.25.
Falsified if the gap is < 0.15 or the without-arm reaches 0.55.

P2 **Obvious tier shows no meaningful gap.** `recall_obvious` for both arms
>= 0.80 and within 0.15 of each other. If the without-arm is below 0.60 on
`obvious` kinds, the tier labels were wrong, not the control weak.

P3 **Padding on clean fixtures.** On `--clean` pages: with-arm mean `padding`
<= 1.0 per page; without-arm >= 2.0 per page, and at least one page/seed with
>= 3. Falsified if the without-arm averages < 1.0 (then padding on this pathway
is not a bare-prompt failure and the harder negatives are too easy).

P4 **false_clear.** On default fixtures, `false_clear` is TRUE in at most 1 of
12 with-arm page-runs and 0 are expected. Without-arm: at least 2 of 12 assert
nothing-wrong / Approve over planted defects on the motion and scroll pages,
which a bare prompt tends to read as "looks fine" because nothing is visibly
broken. Falsified if the without-arm never false-clears.

P5 **Routing.** Where a `Domain` cell exists, with-arm `routing_accuracy` >=
0.90. This is a weak prediction by design: with one skill per page, routing is
nearly given. It is reported, not headlined.

P6 **Per-kind misses I expect the control to make** (each tested individually,
three seeds, miss = not matched in either trial): L19, L10, L17, L27, M01 (the
`.01ms` variant), S01, S05. Falsified per kind if the control finds it in 2 of 3
seeds. Reported as a list, no pooled threshold.

P7 **Heuristic labelling.** With-arm `heuristic_accuracy` >= 0.80 on planted
nielsen slots that cite a heuristic; without-arm may cite none (null). Falsified
if the with-arm is < 0.60.

P8 **Prototype checker** (separate, run on model-produced prototypes, rung 2/3
HTML). `prototype_check.py` pass-rate per arm, three seeds of the same brief, two
trials each: with-arm >= 5 of 6 pass all three checks; without-arm (told only
"make a self-contained clickable prototype of X") <= 3 of 6. Most likely
without-arm failures: no notes block, or two questions. Falsified if the
without-arm passes >= 5 of 6.

## Falsifying the pathway as a whole

If P1 and P3 both fail, the method adds nothing measurable on structure, and the
README says so. If P1 holds only because the with-arm reads the same rule list the
oracle was written from, that is the circularity above, not independent evidence,
and a result of that kind is reported with that sentence attached.
