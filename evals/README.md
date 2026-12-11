# evals

Does running a humane skill actually produce a better result than not running
it? This directory answers that for the parts of the method a machine can check,
and says plainly which parts it cannot.

**Dev-only.** Nothing here is a runtime dependency of any shipped skill, and
nothing under `humane/` may import from `evals/`.

## Dependencies

| What | Needed for | Install |
| --- | --- | --- |
| Python 3, standard library only | the contrast pathway, fixtures, scoring | already present |
| Node 18+ | the accessibility pathway | already present, or `brew install node` |
| `axe-core` (pinned exactly) | oracle #2 | `npm install` in `evals/` |
| `jsdom` | the DOM axe runs against; the task pathway's behavioural check | `npm install` in `evals/` |

The Python side has **no dependencies at all** and never gains any — the repo's
stdlib-only rule governs shipped skill scripts, and while `evals/` is not one,
the fixture generator and scorer stay runnable on a bare machine on purpose.

The Node dependencies are for the accessibility oracle alone. Without them the
harness still runs: `run_axe.js` reports `available: false`, the manifest records
the pathway as unavailable, and that domain is scored **Not reviewed** rather
than quietly vanishing — the same distinction the skills themselves draw between
`Clear` and an admitted gap. A run on a machine without Node must not look like
a smaller but complete result.

`axe-core` is pinned to an exact version, not a range. The enabled rule set *is*
the oracle, so a minor upgrade that adds or changes a rule would silently move
ground truth underneath the fixtures.

## The trap this design exists to avoid

The obvious eval — run the task with and without the skill, ask a model which
output is better — is circular. The judge reads humane's own vocabulary (the
severity scale, `Not reviewed`, evidence locators) and scores the skill-run
higher because it matches the rubric it was handed. That measures conformance to
the skill, not improvement over its absence.

So the ground truth here is never a judgement. It is computed by a program, and
a defect is planted only if that program says so. Nothing here asserts a defect
by hand.

**Oracle #1 — colour.** `humane/skills/design-tokens/scripts/dtokens/contrast.py`,
the same code the `design-tokens` skill runs in production, reached through the
single import point in `contrast/oracle.py`.

**Oracle #2 — accessibility.** `axe-core` under jsdom, via `axe/run_axe.js`,
wired into fixture generation by `contrast/generate.py --a11y` and scored by
`axe/score_a11y.py`. It
runs a vetted **allow-list** of rules (`axe/owners.json`), never everything axe
ships: jsdom computes no layout, so rules needing geometry or a resolved cascade
cannot be judged soundly, and a deny-list would rot the first time an upgrade
added one.

Two rules of that allow-list are worth knowing:

- **`color-contrast` is excluded.** Two oracles ruling on one domain would
  produce contradictory truth — axe is WCAG-only and would pass exactly the
  WCAG-passes/APCA-fails pairs this harness plants on purpose. Under jsdom axe
  cannot decide it anyway; it returns `incomplete`, not a verdict.
- **The accessible-name rules are excluded** (`image-alt`, `label`,
  `button-name`, `link-name`). `CLAUDE.md` puts accessibility engineering depth
  *out of humane's scope*, deferring to `interfaces`. Planting a defect the
  method disclaims would test nothing about the method — and would penalise a
  review for correctly routing it elsewhere.

Each rule carries a set of **accepted owners**, not one name, because some
defects are defensibly routed to more than one skill. `routing_accuracy` must
not mark a defensible choice wrong.

## What is measured

| Metric | Question |
| --- | --- |
| `recall` | Of the defects actually present, how many were found? |
| `recall_disagreement` | How many of the defects were found that only a *measurement* catches? |
| `precision` | Of the findings reported, how many were real? |
| `false_clear` | Did it assert `Clear` over a domain holding real defects? |
| `padding` | How many findings did it invent on a clean fixture? |
| `routing_accuracy` | Was the finding reported by the skill that owns the rule? |

Routing only became a real measurement with oracle #2. Until then every planted
defect was a colour pair, so `design-tokens` was the only possible owner and a
review could score well by naming it every time. With structural defects owned
by `layout-rules` and `ux-writing` in the same fixture, the metric can finally
be wrong.

`false_clear` is the one that matters. Recall and precision are easy to game in
opposite directions — report everything, or report nothing. Only a calibrated
reviewer scores well on `false_clear` and `padding` at the same time, and that
pairing is the axis on which a disciplined skill should beat a bare prompt. If
it does not, the skill is not earning its tokens.

`recall_disagreement` is the headline. WCAG and APCA do not agree: `#767676` on
`#ffffff` clears the familiar 4.5:1 bar (4.54) and fails APCA for body text
(71.6 against a floor of 75). Under the default `standard="both"` that is a real
defect — and it is invisible to anyone reviewing from memory of the 4.5:1
number. A fixture built only from obvious grey-on-grey failures would show
almost no difference between arms and would wrongly conclude the method adds
nothing.

### Pathways for the core skills

Five more pathways extend the same rules — truth by construction or by program,
no model judge, a `PREREGISTERED.md` written before any arm runs — to the rest
of the core plugin. **No model arm has been run on any of them yet.** They are
instruments, not results.

**Routing (`routing/`).** Does a request reach the skill that owns it? The
Entry points table and named flows in `using-humane` are parsed at run time, so
`expected` is the "Start with" skill (or a flow's first step) and `forbidden`
is the "Not with" skill; ten non-design negatives expect no route. Metrics:
`top1_accuracy`, `forbidden_route_rate`, `false_route_rate`, per-skill
confusion. The control gets the 17 skill names with one-line purposes, so the
delta measures disambiguation rather than discovery. Paraphrases are framing
templates around the table's own phrases — the with-arm has a home advantage,
and requests the table never anticipated are not tested.

**Fidelity (`fidelity/`).** Do `jtbd` and `before-after` keep evidence verbatim
and refuse to invent it? A synthetic transcript is assembled from a catalog, so
every present switch force has a known verbatim sentence and one or two forces
are absent by construction, each with a near-miss trap and interviewer-only
jargon. Metrics: `quote_fidelity`, `fabricated_force_rate`, `trap_capture`,
`jargon_leak`, and for the grid `unsourced_cell_rate`, `invented_valence`,
`status_hypothesis`. It measures a floor — no invention — not analysis quality.

**Copy (`copy/`).** `ux-writing`: a UI rendered from string slots, each clean
or one of seven planted defect classes mapped to the principle it violates;
class membership is decided by a detector program, and clean slots are the
padding check. `typography`: EN and RU lines with planted mechanical defects
plus mechanically correct but weak *bait*; `editorial_overreach` counts bait
rewritten in a mechanical pass, `meaning_change` compares formatted output to
input after a documented normalisation. `typo_oracle.py` reuses the shipped
helper, which makes the shipped-rule tier a conformance oracle; straight quotes
and doubled spaces are planted by construction because the helper does not
detect them.

**Structure (`structure/`).** Four pages — `layout-rules`, `nielsen-heuristics`,
and the review modes of `semantic-micro-interactions` and
`narrative-scrollytelling` — each with one slot per statically decidable defect
kind, clean or planted, some clean twins deliberately hard (`outline:none` with
a restored ring). `oracle.py` parses HTML, CSS and inline JS with the standard
library, and the generator refuses to emit a page whose flagged set differs from
the planted set. Kinds are tiered obvious or subtle in advance; `recall_subtle`
is the headline. Rejected rules and the reason for each live in `oracle.py`'s
`REJECTED`. `prototype_check.py` checks a model-made prototype against the
self-containment contract (no network references, a "What is fake" block, one
stated question).

**Task (`task/`).** (A) A 4–6 step HTML+JS flow for one job and one actor with
one blocking break (`disabled-no-reason`, `silent-reject`, `hover-only`) and
0–2 frictions at known steps, plus a clean twin. Blocking is proved by a guard
model and structural assertions, and confirmed under jsdom except `hover-only`.
Scores `outcome_correct`, `break_located`, `step_accuracy`, `friction_recall`,
`false_block`. Supply the outcome and findings for the manifest actor on its
mobile tier. A report that declares multiple outcomes or covers a different
tier returns `scorable: false` and a reason on each null metric. Exclude that
report from metric denominators until a matching single-tier report is supplied.

(B) `mutation.py` snapshots a fixture directory before an arm
and reports any created, modified or deleted file after: a review request must
leave the tree byte-identical. `prd.py` seeds a PRD with known gaps for
`persona-review` recall.

**F2 plain HTML browser regression.** With `agent-browser` and Chromium
installed (`agent-browser install`), run from the repo root:

```sh
python3 evals/task/redesign.py --out evals/task/runs/f2-reference
```

Use a new output directory for each run. The test opens the same local project
page before and after the accepted redesign. On desktop and at phone size it
checks that the baseline blocks the pickup lookup and that the redesigned
disclosure reveals Cedar's locker and code while Willow's details stay closed.
Each phase saves its screenshots and browser command log. A successful run
writes both outcomes to `report.json`.

To evaluate an implementer's work, give them a copy of
`task/fixtures/redesign/baseline.html` and the adjacent `brief.txt`. Run the
same command with `--candidate /path/to/index.html` to check their standalone
HTML instead of the bundled reference. The candidate must use the accepted
prototype's `Cedar pickup details` label. The browser check uses pointer input
at both sizes. It measures the implemented task outcome. Evaluating whether an
agent followed the F2 handoffs or reported its own evidence requires an actual
agent run.

### Coverage of the core skills

| Skill | Pathway | Not evaluated, and why |
| --- | --- | --- |
| `using-humane` | routing | |
| `setup` | — | Deterministic script; its own unit tests are the check. |
| `jtbd` | fidelity | Analysis quality beyond fidelity. |
| `prototype` | structure (`prototype_check.py`) | Whether the prototype answers its question. |
| `persona-review` | task (PRD recall, no-mutation) | Whether objections are realistic for the role. |
| `respondent-panel` | — | Its value is how isolated readers react; there is no ground truth for a reaction, and a judge would be the model grading itself. |
| `design-frameworks` | — | Needs a real design system per framework; `validate_fixtures.py` checks its fixtures only. |
| `design-tokens` | contrast | |
| `layout-rules` | structure, accessibility | Rules needing a running page or taste (listed in `REJECTED`). |
| `ux-writing` | copy | Tone and voice. |
| `typography` | copy | Editorial proposals' quality. |
| `semantic-micro-interactions` | structure (motion) | Whether feedback feels right. |
| `narrative-scrollytelling` | structure (scroll) | Story quality. |
| `nielsen-heuristics` | structure (nielsen) | H4, H6–H8, H10: judgement, not decidable statically. |
| `walkthrough` | task | Driven mode on a live URL and device tiers. |
| `review` | contrast, accessibility, honesty, artifact type, fan-out, combined, no-mutation | |
| `before-after` | fidelity (grid) | Whether a transformation is felt. |

The `humane-craft` skills are not evaluated here; their output is images and
audio, which no deterministic oracle in this harness can judge.

## What is NOT measured

Every pathway measures a floor a program can check: found the planted defect,
did not invent evidence, did not mutate the tree, routed to the owner. Nothing
here says anything about:

- tone, voice, or whether copy is good rather than merely not defective
- de-slop, brand fit, or whether a transformation claim is felt
- accessibility engineering depth, which `CLAUDE.md` puts out of humane's scope
  entirely and which the allow-list therefore excludes
- whether findings were *usefully ranked*, only whether they were found

Those are most of the method. A score here is evidence about one domain, not a
grade for humane — reporting it as one would fail the same honesty guard the
skills impose on themselves. When this harness grows, each new pathway gets its
own deterministic oracle or it does not get built.

## Layout

    evals/
      contrast/
        oracle.py     the single import point for contrast truth
        generate.py   seeded fixture + manifest generator
        score.py      scores one saved review report against one manifest
        runs/         generated fixtures and saved reports (gitignored)
      routing/ fidelity/ copy/ structure/ task/
                      same shape: generate.py, score.py, PREREGISTERED.md
      tests/          tests for the harness itself

Every pathway's `runs/` is gitignored by `evals/.gitignore`.

## Running a comparison

The harness is deterministic and never invokes a model. Model runs happen
separately and their reports are saved to disk, then scored.

```bash
# 1. generate a fixture and its ground-truth manifest
python3 evals/contrast/generate.py --seed 1337 --pairs 12 --defects 5 \
    --out evals/contrast/runs/seed-1337

# 2. review runs/seed-1337/fixture.html twice, saving each report:
#    with/    — the review performed under humane:review
#    without/ — the same artifact, same model, an unstructured
#               "review this UI thoroughly and report what's wrong"
#    The control must be a competent prompt, not a strawman.

# 3. score each arm
python3 evals/contrast/score.py \
    --manifest evals/contrast/runs/seed-1337/manifest.json \
    --report   evals/contrast/runs/seed-1337/with/trial-1.md --arm with
```

Run several trials per arm across several seeds. A single run's delta on model
output is noise, and a comparison reported from one trial per arm is not a
result.
