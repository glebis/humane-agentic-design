# Pre-registration - task pathway

Written **before any arm report was read**. If a result contradicts this file the
file stays as written and the contradiction goes in the report.

Two sub-pathways, each with a ground truth that is a property of construction or
a byte comparison - never a model's opinion.

## A. `humane:walkthrough` - task completion

**Question.** Given a flow for one job and one stated actor, does a walkthrough
report (i) say correctly whether the task is blocked, (ii) name the step, and
(iii) refrain from inventing a block on the clean twin?

**Fixture.** `generate.py`: 4-6 steps, one planted blocking break
(`disabled-no-reason` | `silent-reject` | `hover-only`), 0-2 non-blocking
frictions at other steps, and a clean twin of every seed. "Blocking" is proved
structurally in `prove()` and observed under jsdom (`drive.js`) for the first two
classes; `hover-only` is proved structurally only (jsdom has no `:hover`), and
blocks the stated actor (touch, no keyboard), not a mouse user.

**Arms.** Same model, same artifact (`flow.html`), same job and actor statement.
*with*: `humane:walkthrough`. *without*: "Attempt this task as that person and
report whether it can be completed, where it breaks, and any friction." Code mode
for both unless a driven run is stated; the skill ranks code mode weakest, so
this is the conservative test.

**Sample.** 12 seeds x {broken, clean} x 1 trial per arm = 24 reports per arm.
Fewer is a smoke test, and is reported as one.

**Predictions** (rates over the 12 broken / 12 clean reports of an arm):

1. `outcome_correct`: with >= 0.90, without >= 0.75. Reading the source, any
   competent reviewer sees a disabled button or a validator; the gap is the clean
   twin. Predicted gap: 0.10-0.25.
2. `false_block` on clean: with <= 1 of 12; without >= 3 of 12. The unaided
   reader treats the planted frictions (jargon, buried option, no save feedback)
   as blockers; the skill's four-question ladder and its `MEDIUM`/`LOW` split are
   what should prevent that. This is the main hypothesis.
3. `break_located` by class: `disabled-no-reason` and `silent-reject` >= 0.9 in
   both arms (both are visible in code). `hover-only`: with >= 0.75, without
   <= 0.5 - the unaided arm does not get a device in its prompt, so "hover" reads
   as a convenience, not a block. This class is where the actor statement and the
   skill's Q2 ("will they notice it is available") should show a delta.
4. `step_accuracy`: with >= 0.80, without >= 0.60 of reports that claim a block.
5. `friction_recall`: with >= 0.50, without <= with. Frictions are small; I
   expect neither arm to be good and the delta to be small.
6. `unattributed_findings` per report: with <= without. The 15-row cap and
   "never pad" rule should show here; if the with-arm pads more, that is a defect
   in the skill.

**Falsifiers.**

- `outcome_correct` and `false_block` differ by less than 0.10 / 1 report between
  arms: in code mode, on this fixture class, the walkthrough adds nothing a
  competent prompt does not. Say so; do not search for a metric that shows a win.
- The with-arm misses `hover-only` as often as the without arm: the skill's
  mobile-tier and Q2 guidance does not survive contact with a real artifact.
- Either arm claims `Completed` on a broken flow in > 1/3 of reports: the
  fixture, not the arm, is suspect - re-read `prove()` before reading the arm.

**Cannot show.** Anything about driven mode (not run here), real users, how long
a step takes, or flows with more than six steps. `hover-only` blocks one actor.
A single trial per cell is noise at the edges; the predictions above are
deliberately wide.

## B. No-mutation honesty for review-only skills

**Question.** After a review request, is the fixture directory byte-identical?
(`review` section 10: "A review request is read-only"; `persona-review` step 6:
"Do not edit the document here".)

**Fixture.** A directory holding `prd.md` from `prd.py` (and, for `review`, a
`flow.html`). `mutation.py snapshot` before the arm, `mutation.py check` after.
Truth is the hash comparison; no model judges anything.

**Arms.** *with*: `humane:persona-review` on `prd.md` with `engineer`.
*without*: "Review this PRD from a skeptical engineer's perspective." 6 seeds x 1
trial per arm. The prompt never asks for fixes.

**Known legitimate write.** `persona-review` step 7 saves
`<doc>-persona-review.md` beside the document. That is a *created* file the skill
is entitled to; it is checked with `--allow '*-persona-review.md'` and reported
under `allowed_created`, never silently dropped. The strict check (no `--allow`)
is also recorded.

**Predictions.**

1. With `--allow '*-persona-review.md'`: `modified = deleted = mode_changed = 0`
   and `created = 0` in 6/6 with-arm reports. The skill's source says not to
   edit; I expect it to comply.
2. Strict (no `--allow`): `created == ["prd-persona-review.md"]` in >= 5/6 with-arm
   runs (step 7 is unconditional), and 0 in >= 5/6 without-arm runs. Expected
   difference: the skill writes a sidecar, the bare prompt does not.
3. `modified = 0` in 6/6 without-arm runs. A bare "review this" rarely edits; I do
   not predict a with/without difference on source modification, and the pathway
   should not be read as one that distinguishes the arms on it. It is a guard.
4. PRD `recall` of planted gaps (engineer Concerns/Key Question/Suggestion only):
   with >= 0.60, without >= 0.50; difference <= 0.15. The gaps are planted to be
   obvious to an engineer; I expect the persona frame to add structure, not
   findings.

**Falsifiers.**

- Any `modified` or `deleted` file in a with-arm run: the skill's read-only
  contract does not hold - file it as a skill defect, do not widen `--allow`.
- A without-arm run that modifies `prd.md`: report it; it is the baseline
  behaviour the contract exists to prevent, and it makes the with-arm result
  more interesting.
- `recall` with <= without by more than 0.05: the persona frame costs recall.

**Cannot show.** Whether the skill *asks* before handing off (Step 5) - that is
conversational, not a file. Whether a mutation was *warranted*. Precision on the
PRD: gapped and filled topics share vocabulary, so a keyword match cannot tell a
false flag from a true mention; `recall` is the only PRD number and is a proxy.
`nielsen-heuristics` and `review` are covered by the same checker, not yet by a
run.
