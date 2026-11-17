# Named flows

A flow is a known sequence of skills for a common job, built only from routes the
graph already declares. Offer the flow when a request matches its trigger. Then
run it one step at a time, and ask before each step, as with any handoff.

How the **Steps** line reads, and how `tests/test_flows.py` checks it:

- `skill` — a humane skill. Each skill after the first must be reachable from an
  **earlier** step in the same flow: the earlier step hands off to it or
  orchestrates it.
- `skill*` — the user enters this skill directly. No earlier step routes to it,
  so it carries the asterisk instead of a declared edge.
- `[gap: …]` — a step no humane skill owns yet. Say so when the flow reaches
  it. Do not improvise the step from memory.

A flow is not coverage. If a step was skipped or did not apply, the report says
so.

---

## F1 — Fix one bad screen fast

**Trigger:** "this screen is bad, fix it", "quick fix pass", "clean this up".
**Steps:** `review`
**In:** a URL or file, and the job the screen serves.
**Out:** the verdict before and after, the findings that cleared, and the
changed files.

Run `review` in `quick` mode. When the user gives permission to fix, run its
fix-and-re-review loop. That loop is part of `review`, so no other step is
needed.

## F2 — Redesign an existing screen

**Trigger:** "redesign this", "this flow needs rethinking", "rebuild this screen".
**Steps:** `walkthrough*` → `nielsen-heuristics` → `review` → `prototype` → `design-frameworks` → `review`
**In:** a live screen, and one job from the `jtbd` corpus.
**Out:** a fitted implementation, with the verdict before and after.

The first `walkthrough` records the baseline: the same task, actor and success
condition that the final `review` re-walks. When the first `review` shows the
structure itself is wrong, it hands to `prototype`, and patching stops.

## F3 — Ship a landing page

**Trigger:** "landing page", "marketing page", "launch page".
**Steps:** `jtbd*` → `before-after` → `ux-writing` → `respondent-panel` → `typography` → `prototype` → `design-tokens` → `walkthrough` → [gap: marketing-layout review]
**In:** a `jtbd` corpus with at least one job and its forces.
**Out:** a page whose wording strangers have read, set under the token system.

`before-after` states the transformation as a hypothesis, and `ux-writing` turns
it into page copy. `layout-rules` covers tool and dashboard UIs only, so no humane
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
