# Graph Mode and Reports

## Graph Mode (visual review)

Trigger on "show me the graph", "visualise this", "open the JTBD graph", "compare my projects",
"where are the opportunities", or after writing a bundle when the user wants to look at it.

```bash
python3 scripts/graph.py                    # every project under the corpus root
python3 scripts/graph.py <corpus_root>/<slug>   # one project
python3 scripts/graph.py --lang ru          # open in Russian
python3 scripts/graph.py --no-serve         # write .graph/ and stop
python3 scripts/graph.py --port 8811
```

**Language.** `--lang {auto,en,ru}` sets the language the viewer opens with; `auto` (default)
follows the browser. There is an EN/RU toggle in the header that overrides it and is remembered
per browser, so precedence runs: what you last picked in the UI → `--lang` → browser locale.
Ask the user which they want if the corpus language and their working language differ.

Only the interface is translated. The record — statements, quotes, forces — always shows as
captured, because translating a verbatim quote destroys the thing that makes it evidence.

Reads the `jtbd.json` files the skill already writes, shapes them into `.graph/data.json`
next to them, copies `templates/graph.html` alongside it, and serves the pair on localhost.
Stdlib only, no build step, no network.

Eleven views over the same record (`VIEW_IDS` in `templates/graph.html`):

| View | Answers | Needs |
|---|---|---|
| **overview** | What is in this corpus at a glance? | core schema |
| **jobs** | What is being hired, across projects? | core schema, `macro` |
| **icicle** | How does the job decompose? | `odi.outcomes[]` with `stage` |
| **landscape** | Which outcomes are worth building for? | `odi.outcomes[]` with importance + satisfaction |
| **table** | What is the shortlist, sortable? | `odi.outcomes[]` (unscored ones still list) |
| **heatmap** | Where is pain concentrated by stage and touchpoint? | `odi.outcomes[]` with `stage` + `touch` |
| **jobmap** | Where in the eight process steps does it hurt? | `odi.outcomes[]` with `stage` |
| **graph** | What depends on what? | `depends_on` at project and outcome level |
| **forces** | Will they actually switch? | `switch_forces` |
| **record** | What did we actually learn? | core schema |
| **evidence** | What do we know versus assert? | `evidence.quotes[]`, `evidence.weaknesses[]` |

Tiers on the landscape are the skill's own: ≥12 prioritize, ≤8 skip, between them marginal.
The `imp = sat` diagonal is drawn — distance above it is the opportunity, continuously, which
is more honest than a hard quadrant boundary.

**It reports gaps rather than hiding them.** A project with no ODI pass gets an empty landscape
that says so; a project with no quotes is called out in Evidence as assertion rather than
finding; missing switch forces are counted. Use it as a review step before handing the bundle
downstream — if a view is empty, that is the pass to run next.

With several projects under the corpus root, the Project rail switches between them or shows all at
once, so outcomes from different projects sit on one landscape for portfolio comparison.

### Corpus level

An optional `corpus.json` at the corpus root (read from `<target>/corpus.json`, else that root)
ties the bundles into a portfolio. All fields are optional; a missing file yields empty lists
and the viewer still works.

```json
{
  "business_outcomes": [{"id": "bo-...", "name": "...", "macros": ["m-..."]}],
  "macros": [{"id": "m-...", "name": "..."}],
  "touchpoints": ["Terminal", "Browser", "Voice", "..."]
}
```

Per-bundle fields the graph now reads (all backward-compatible — old bundles still shape):

- `macro` — one macro id from `corpus.json`. Validated; an unknown id is nulled with a warning.
  Every project maps to exactly one macro.
- `context` — short variant qualifier (e.g. `"RU-market"`), `""` when not applicable.
- `actor` — free-text role string, passed through as `""` when absent.
- `depends_on` (project level) — list of other project slugs.

Per ODI outcome:

- `stage` — one of `define|locate|prepare|confirm|execute|monitor|modify|conclude`.
- `touch` — the touchpoint (surface) where that outcome lives; a free string, not hard-validated
  against `touchpoints`.
- `evidence` — list of this bundle's own `evidence.ledger` ids that support the outcome; ids not
  in the ledger are dropped with a stderr warning. Empty when no quote genuinely maps.
- `depends_on` — cross-references to other outcomes as `"other-slug:oN"` (N = 0-based index in
  that project's `odi.outcomes`) or a bare `"other-slug"`.

---

## Reports (executive summary)

Trigger on "give me the exec summary", "one-pager for a stakeholder", "summarize this for
someone with three minutes", or after a bundle is written and the reader needs prose, not a graph.
Where **Graph Mode** is for interactive review, this writes a static one-page Markdown read.

```bash
python3 scripts/report.py exec-summary <slug>          # one project → <root>/<slug>/exec-summary.md
python3 scripts/report.py exec-summary --all           # whole corpus → <root>/exec-summary.md
python3 scripts/report.py exec-summary <slug> --lang ru # Russian headings
python3 scripts/report.py exec-summary <slug> --out PATH   # --root overrides corpus_root
```

Single-project output: title + hook, the job triple as one paragraph, top 3 opportunities
(imp/sat/opp, tier, evidence ids, one-line "why it matters"), switch forces in two sentences,
evidence health, the single most load-bearing quote, open-questions count with the top two, and
a mechanically-derived next move (worst-served outcome + its stage). Corpus mode: one line per
macro ranked worst-served first, a corpus-wide top-5 outcomes table, evidence-thin projects, and
the same next move across the portfolio.

Same honesty discipline as the graph: a `creator-estimate` ODI note prints a visible caveat line;
partial/unknown forces are shown as such; no adjectives that are not in the data. `--lang` sets
only the report's headings — statements and quotes stay as captured.

---
