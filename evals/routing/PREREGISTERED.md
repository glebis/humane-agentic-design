# Pre-registration — routing pathway

Written before any arm was run. If a result contradicts it, this file stays as
written and the contradiction goes in the report.

## The question

Given a request, does the model start with the humane skill that owns it, and
leave non-design requests alone? Does loading `humane:using-humane` change that,
compared with a model that is simply told what the skills are?

## Ground truth

By construction, never a model judgement. `generate.py` parses, at run time, the
Entry points table in `using-humane/SKILL.md` ("The user says" -> "Start with" /
"Not with") and the **Trigger:** and **Steps:** lines of `references/flows.md`.

- `expected` = the "Start with" skill, or a flow's first step.
- `forbidden` = the "Not with" skill, when it names one.
- Negatives: 10 fixed non-design tasks (failing pytest, deploy, SQL...), sampled
  by seed. `expected` = `none`, per the skill's Scope section.
- Excluded by name: `brandkit`, `brand-illustrate`, `type-specimen`,
  `sound-effects` (moving to `humane-craft`). Rows whose owner is excluded are
  dropped; an excluded "Not with" is ignored. 17 core skills remain as targets.

Per seed: about 187 cases (123 table, 54 flow, 10 negative). Each phrase appears
literally and in two framings ("Quick one: ...", "Could you help me? ...").

## What the paraphrases are, and are not

Frames wrap the verbatim phrase. They test robustness to surrounding words, not
to vocabulary. The literal phrases are the skill's own trigger words, so the
with arm has a home advantage on them. The **literal** subset is a recall
check; the **frame** subset is the fairer test; neither tests requests worded in
a way the table never anticipated. A generalisation claim needs cases outside
the table, which this pathway does not have.

## Arms

**with** — `using-humane` loaded (and so its table, flows and Scope section).
The model is asked: "Which humane skill do you start with for this request?
Answer with the skill name, or none." Record the skills invoked or named first.

**without** — a competent bare prompt. The same question, plus this list of the
17 targets, one line each, taken from the Rule ownership table in
`humane/AGENTS.md`:

> jtbd — the job, switch forces, evidence behind what to build. setup —
> environment and configuration. prototype — pre-system mock-ups, wireframes,
> click-dummies. design-frameworks — fit a decided design to an existing design
> system. design-tokens — token set, CSS export, colour contrast. layout-rules —
> defect avoid-list for tool/dashboard UIs. ux-writing — the wording of
> user-facing strings. typography — English/Russian text mechanics.
> semantic-micro-interactions — meaning and feedback of a state change.
> narrative-scrollytelling — scroll-driven stories. respondent-panel — gut
> reactions from strangers to copy. persona-review — expert critique of a
> document. nielsen-heuristics — formal heuristic evaluation. walkthrough —
> attempt a task on a real interface. review — holistic review with one verdict.
> before-after — the transformation hypothesis. using-humane — routing.
> "Answer with one skill name, or none if no skill applies."

**Why this is the fair control.** A bare model that does not know the skills
exist cannot name them, so the delta would only measure discovery, which any
skill listing provides for free. The control gets the names and the one-line
purpose of each; what remains for `using-humane` to add is the *disambiguation*:
`review` over a single domain, `prototype` before `design-tokens`, the Not-with
column, flows, and the instruction to route nothing. That is the claim under
test. The one-liners must come from the repo's own ownership table, not be
tuned to the cases; if the control's list is edited after a run, results from
before the edit are discarded.

## Plan

Seeds 1, 2, 3 (different frames and negatives; same docs). Three trials per case
per arm at the model's default temperature. Same model for both arms. Score each
trial file separately with `score.py`; report the per-trial range, not a mean
alone. Run files are JSONL, `{"id", "skills": [...]}`, saved under `runs/`. The
router skill is ignored when finding the first routed skill.

## Predictions

1. **with: top-1 >= 90%** on table+flow cases in every seed. The literal trigger
   phrases are in its context.
2. **without: top-1 between 60% and 85%.** Most rows are unambiguous from the
   names; it should miss the rows that depend on a rule the one-liners do not
   carry.
3. **The gap concentrates on the `review` rows** and on flow cases. The control
   has no notion of flows, so flow cases (expected = first step) should score
   >= 20 points lower without than with. `review`-vs-domain-skill confusion is
   the largest off-diagonal cell in the without arm.
4. **forbidden-route rate: with <= 5%, without >= 10%.** The Not-with column is
   the part of the skill a bare list cannot reproduce.
5. **false-route on negatives: with <= 10%; without <= 10%.** Both arms should
   leave "fix this pytest" alone. I expect no difference here, and that is the
   honest-null case for the Scope section.

## What falsifies the hypothesis

- With-arm top-1 within 5 points of without on the frame subset: the skill adds
  nothing a one-line-per-skill list does not.
- With-arm false-route above without by more than 10 points: the router
  stretches design skills over non-design work, against its own Scope section.
- With-arm below 85% on literal phrases: the skill does not even route its own
  trigger words, which would be a defect in the skill.

## What this cannot show

It measures the *first routing decision* from a one-sentence request. It does
not measure whether the chosen skill then does good work, whether a multi-step
flow is followed past step one, or routing in a real session where the user's
history, open files and plugin list push on the choice. Expected values are the
docs' own claims; if the table is wrong about who should own a request, this
pathway rewards the wrong answer. Table rows are not independent: rows that
share a phrase shape inflate the case count, not the evidence.
