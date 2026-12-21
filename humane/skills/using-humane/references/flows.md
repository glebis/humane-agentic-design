# Named flows

A flow describes a route from an entry artifact to a result. Offer it when the
request matches its trigger. Once the user requests or accepts the sequence,
carry each result forward under the [handoff rules](../SKILL.md#honesty-guards).

Each **Steps** line describes one route. When a flow has alternatives, follow
the line that matches the project. `tests/test_flows.py` checks each route.

- `skill` — a humane skill. Each skill after the first must be reachable from an
  **earlier** step in the same flow: the earlier step hands off to it or
  orchestrates it.
- `skill*` — the user enters this skill directly, including by requesting a
  flow that calls for it after work outside Humane.
- `[gap: …]` — a step no humane skill owns yet. Say so when the flow reaches
  it. Do not improvise the step from memory.

Report which steps ran, which were skipped and why. If a missing input blocks
a later step, name the input and the step that needs it.

---

## F1 — Fix one bad screen fast

**Trigger:** "this screen is bad, fix it", "quick fix pass", "clean this up".
**Steps:** `review`
**In:** a URL or file, and the job the screen serves.
**Out:** the verdict before and after, the findings that cleared, and the
changed files.

Run `review` in `quick` mode. If the request includes fixes, continue into
its fix-and-re-review loop. A review-only request ends with the findings and
verdict.

## F2 — Redesign an existing screen

**Trigger:** "redesign this", "this flow needs rethinking", "rebuild this screen".
**Steps:** `review` → `prototype` → `design-frameworks` → `review` (framework fit)

**Steps:** `review` → `prototype` → [gap: project implementation] → `review*` (no framework fit needed)
**In:** a live screen and a job for a specific actor, from the corpus or brief.
**Out:** a baseline verdict. For an implemented change, include the new verdict
and the before and after task evidence.

Start with one `review` of the current screen. Its `walkthrough` captures the
baseline and its `nielsen-heuristics` pass inspects the interface. If the
structure supports the job, report the findings and use the review's
fix-and-re-review loop for any local fixes the user requested.

When the findings show that the job calls for a different structure, hand the
open design question to `prototype`. Once the structure is accepted, carry the
prototype and baseline task evidence into the applicable route.

- If the structure needs fitting to an existing design system, use
  `design-frameworks` and its operation preview. Its fallback for an
  unmatched preset stays read-only.
- If no framework fit is needed, as with a plain HTML screen, give the
  accepted prototype and baseline to the project implementer. An
  agent asked to implement can make the authorized project changes itself.
  If the request ends at design, deliver the handoff and stop there.

Once an implementation is available, give `review` the changed screen and the
baseline evidence. For a requested end-to-end flow, resume directly and
re-walk the same task on that screen.

## F3 — Ship a landing page

**Trigger:** "landing page", "marketing page", "launch page".
**Steps:** `jtbd*` → `before-after` → `ux-writing` → `respondent-panel` → `typography` → `prototype` → `art-direction` → `design-tokens` → `walkthrough` → [gap: marketing-layout review]
**In:** a `jtbd` corpus with at least one job and its forces.
**Out:** a page with a visual direction and a checked primary action where operable.

`before-after` states the transformation as a hypothesis, and `ux-writing` turns
it into page copy. Use `respondent-panel` only for requested synthetic
reactions. Use `art-direction` for composition in context. `layout-rules` covers tool and dashboard UIs only, so no humane
skill reviews a marketing layout's structure. Report that domain as **Not
reviewed**.

## F4 — Localize to Russian

**Trigger:** "localize to Russian", "RU version", "переведи интерфейс".
**Steps:** `ux-writing*` → [gap: translation] → `typography` → `layout-rules*` → `walkthrough*`
**In:** settled English source strings.
**Out:** RU strings with mechanics applied, and a walkthrough in the RU locale.

`ux-writing` settles the source first. Translation has no humane owner, so the
user or their translator supplies it. `layout-rules` rule 27 and the expansion
checks run on the translated build. The walkthrough runs in the RU locale.

## F5 — Audit a competitor

**Trigger:** "audit a competitor", "how does X do this", "why do people use X".
**Steps:** `walkthrough*` → `nielsen-heuristics` → `jtbd`
**In:** a competitor's live product, and one job.
**Out:** Pull and Habit forces, with the walkthrough as evidence.

Record what you observe on the competitor's product as observed evidence in the
`jtbd` ledger. Do not record it as a quote from a person.

## F6 — Evaluate after launch

**Trigger:** "did it work", "after launch", "mine the reviews since release".
**Steps:** `jtbd*` → `before-after` → [gap: outcome check]
**In:** real reviews, support tickets, or metrics from after the release.
**Out:** each `before-after` claim marked as supported or contradicted by the
new evidence.

`jtbd` mines the new evidence into the corpus. `before-after` lists the
transformation claims that were made. Comparing the two is the outcome check,
and no skill owns it yet. Present the claims and the evidence side by side, and
let the user judge each one.
