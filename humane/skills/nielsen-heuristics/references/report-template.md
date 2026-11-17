# Report Template

The canonical output format. Keep it stable across runs — consistency is the deliverable. Two variants: **Evaluation mode** (scored) and **Design-risk mode** (unscored). A worked example finding is at the bottom to anchor severity calibration.

---

## Evaluation mode template

```markdown
# Heuristic Evaluation — <artifact name/URL>

**Mode:** Evaluation · **Input type:** <screenshot | live URL | codebase>
**Inventory examined:** <list of screens / elements / flows / files walked>

## Findings

| Severity | Location | Before | After | Why |
| --- | --- | --- | --- | --- |
| 4 → HIGH | <locator, every affected one> | <observed behavior> | <concrete fix> | H<n> — <impact> |
| 2 → MEDIUM | <locator> | <observed> | <fix> | H<n> — <impact> |

(Severity: the 0–4 score, then its shared level per the normalization table in `humane:review`. Cap 15; no findings is a valid result.)

## Considered but Rejected
- <candidate inspected and not reported> — <why it is not a violation>
- ... (2–5 real candidates)

## Verification
- **Checked:** <what was inspected, and how — clicked, read source, viewed at width N>
- **Not verified:** <what could not be observed, and why — never a finding>

## Verdict
**<Block | Needs changes | Approve>** — scoped level: **<Blockers present | Major issues | Minor issues only | No blockers found in heuristic inspection>**
<one-line justification>
_Caveat: a single evaluator finds only ~1/3 of usability problems; 3–5 evaluators are recommended for confidence. This is not a "ready to ship" sign-off._

## Appendix — rollup by heuristic
| Heuristic | Max severity |
| --- | --- |
| H1 — Visibility of system status | <4…0 / None / N/A — reason> |
| ... H2–H10; every heuristic appears ... | |

## Top 3 prioritized fixes (optional)
1. **<heuristic>** — <fix> (4 → HIGH) — <why highest leverage>
```

---

## Design-risk mode template

```markdown
# Heuristic Design-Risk Review — <spec/JTBD name>

**Mode:** Design-risk review · **Input type:** <interface description | JTBD/spec doc>
**Sections reviewed:** <list of spec sections / described flows>

> These are UNSCORED risk flags for an interface that does not yet exist. No severities are assigned.

## Risk flags by heuristic

### H1 — Visibility of system status
- **[Risk]** <what the design direction puts at risk>. *Evidence:* "<quoted spec sentence>" or <named gap>. *De-risk by:* <what to specify>.

... (repeat H2–H10; note "No risk identified" or "Not addressed by spec" where apt) ...

## Risk summary
- **Highest-risk heuristics:** <e.g. H5, H9 — no error states specified>
- **What to specify next to de-risk:** <concrete additions to the spec>
_No scored verdict: there is no running system to inspect. Re-run in Evaluation mode once a build or prototype exists._
```

---

## Worked example finding (calibration anchor)

For a checkout page (live URL):

> ### H5 — Error prevention · rollup: Sev 4
> - **[Sev 4]** The "Delete account" button executes immediately on click with no confirmation; the account and its order history are unrecoverable. *Evidence:* clicked `button.danger#delete-account` on `/settings` — page navigated straight to a "Deleted" state, no dialog. *Fix:* add a typed-confirmation dialog ("type DELETE to confirm") and a 30-day soft-delete grace period.
> - **[Sev 2]** The phone field accepts free text with no format mask, so users submit unparseable numbers. *Evidence:* `input#phone` on `/checkout` accepted "call me". *Fix:* add an input mask and inline validation.

Why Sev 4 vs Sev 2: the delete is **catastrophic** (data loss, irreversible, high impact) → 4. The phone field is a recoverable, low-frequency slip → 2. This gap is the calibration reference — do not inflate minor cosmetic issues toward the top of the scale.
