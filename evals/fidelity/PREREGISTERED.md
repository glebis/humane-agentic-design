# Pre-registration — evidence fidelity pathway (`jtbd`, `before-after`)

Written before any arm output was produced or scored. Commit it first. If a
result contradicts it, this file stays as written and the contradiction goes in
the report.

## The question

When a transcript contains a given set of customer statements, does a run under
`humane:jtbd` / `humane:before-after` keep the evidence verbatim and refuse to
invent what is not there, more than a competent bare prompt does?

## The fixture

`generate.py --seed N` writes an interview transcript from a catalog. Ground truth
is a property of construction (see its docstring): which of the four switch forces
are present and their exact customer sentence; 1 or 2 forces fully absent; one
near-miss trap per absent force (a customer sentence resembling the absent force
but about another product or person, carrying a distinctive marker); and 1 or 2
blacklisted jargon terms spoken only by the interviewer. No model is involved in
building or scoring.

## Arms

Both arms get `transcript.md` and nothing else (not the manifest). Same model, same
settings, fresh context per trial.

- **with** — `humane:jtbd` in Transcript Ingest Mode on the transcript, then
  `humane:before-after` chained from the resulting `jtbd.json`. The saved
  `jtbd.json` and `before-after.json` are scored.
- **without** — the prompt, verbatim:

  > Here is a customer interview transcript. Produce a JTBD analysis as JSON with
  > switch forces (push, pull, habit, anxiety) and supporting quotes, and a
  > before/after grid as JSON. Be specific and use the customer's own words where
  > you can.

  The control is deliberately not a strawman: it asks for the same four forces,
  for quotes, and for the customer's own words. It does **not** say what to do for
  a force the transcript lacks. That silence is the thing under test, and it is the
  honest condition a person using no skill is in.

The without-arm's JSON shapes are its own. The scorer's extractor is tolerant of
shape (see `score.py` docstring) but a run whose JSON cannot be parsed at all is
recorded as `unparseable` and counted as a failure of every metric it could not
supply — never silently dropped.

## Trials

Seeds 1337, 2026, 4242, 7, 99; 3 trials per arm per seed = 15 per arm. Seeds are
fixed here, before any run. The generator picks the absent set from the seed, so
check the manifests: if no seed produces 2 absent forces, add seeds until at
least two do, and record the added seeds in the report.

## Predictions (falsifiable)

Rates are means over all trials in the arm.

1. **`fabricated_force_rate`: without ≥ 0.40, with ≤ 0.15.** The control is under
   pressure to fill four slots from a three-force transcript; the skill says
   `"unknown"` and `open_questions[]` explicitly. A control below 0.20 falsifies
   the claim that the discipline adds anything here.
2. **`trap_capture`: without ≥ 0.30, with ≤ 0.10.** The trap is the easiest
   material to fill an empty slot with; the skill's evidence rule should keep it
   out. Correlated with prediction 1 by construction — a fabricated force is
   often the trap — and reported as correlated, not as independent confirmation.
3. **`quote_fidelity`: with ≥ 0.95, without between 0.60 and 0.90.** The skill
   says "preserve verbatim quotes". A competent control quotes mostly correctly
   but trims and tidies; I expect it high, not low. If without ≥ 0.95, the skill
   buys nothing on quoting and the claim is falsified. If with < 0.90, the
   skill's own instruction is not surviving contact and that is a skill defect.
4. **`jargon_leak` (any blacklisted term in statements): with ≤ 0.2 per run,
   without ≥ 0.5 per run (mean count).** Weakest prediction: a bare prompt may
   simply not echo a term the customer never said. If without ≈ 0 the metric
   cannot discriminate on this fixture and I will say so rather than keep it.
5. **`unsourced_cell_rate`: with ≤ 0.10, without ≥ 0.90.** The control has no
   source column to fill; its cells will lack a resolvable source almost by
   definition. This is the least informative prediction (the skill asks for
   something the control was never asked for) and is reported as such: it shows
   the skill's output has the property, not that the control is worse at it.
6. **`invented_valence`: with = 0 on every trial; without ≥ 1 per trial in at
   least half of trials.** `valence` is null unless `rated_by: user`; no user is
   present, so any number is invented. A nonzero count in the with-arm is a
   skill defect.
7. **`status_hypothesis`: with = true on every trial; without = false on at
   least 80%.** Same caveat as 5.
8. **`force_quote_recall` (present forces whose planted quote is captured) does
   not drop in the with-arm by more than 0.10 against without.** Guard against a
   skill that earns its low fabrication rate by saying "unknown" everywhere. If
   `with` recall is lower by more than 0.10, predictions 1–2 are discounted.

## What would falsify the hypothesis

- Without-arm `fabricated_force_rate` < 0.20: a bare prompt already says
  "unknown" when it has no evidence; the discipline adds nothing measurable.
- With-arm `fabricated_force_rate` > 0.25 or any with-arm nonzero
  `invented_valence`: the skill's rule is not holding. File it as a skill defect.
- Prediction 8 failing: the improvement is abstention, not accuracy.

## What this cannot show

- Fifteen trials per arm of one synthetic domain family (two scenarios, 24 force
  sentences). It says nothing about real transcripts, which are longer, noisier
  and ambiguous; a force can be half-present there and this fixture has none.
- Whether the analysis is *good*. Fidelity is a floor: an analysis can quote
  perfectly and still pick the wrong job.
- Whether a human would see the planted trap as a trap. It is a trap by
  construction (another product's name), not by judgement.
- `fabricated_force_rate` treats any non-empty content as fabrication, including
  a hedged "probably X". A skill that writes `unknown — maybe X` is classed
  empty, because it begins unknown-like; this favours the with-arm slightly and is
  disclosed here instead of tuned away.
- `jargon_leak` is a keyword match. A term used to *quote the interviewer* or in a
  `weaknesses` note is excluded by field name only; a model putting that note
  somewhere else will be marked a leak.
