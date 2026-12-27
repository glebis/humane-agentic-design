# Agent guidance

Canonical guidance for agents working in this repository. Root `AGENTS.md` and
`CLAUDE.md` load this file; update this file rather than maintaining separate
host-specific copies. It ships inside the plugin so skill ownership references
remain available after installation. Maintainer commands below run from the
repository root unless a command changes directory.

## What this repository is

`humane` — a design *method* cycle packaged as two Claude Code plugins in one
marketplace, portable to other agents: `humane` (21 core skills) and
`humane-craft` (4 brand and asset skills, which require the core). It covers the work around an
interface: what to build (`jtbd`), for whom (`persona-review`,
`respondent-panel`), under which system (`design-tokens`) and constraints
(`layout-rules`), in which words (`ux-writing`), audited (`nielsen-heuristics`)
and expressed as transformation hypotheses (`before-after`). English/Russian
text mechanics (`typography`), bounded feedback (`semantic-micro-interactions`),
and scroll narratives (`narrative-scrollytelling`) complete the core.
`humane-craft` holds identity (`brandkit`), asset production (`brand-illustrate`),
typeface selection (`type-specimen`), and optional audio (`sound-effects`). It is
the only plugin that calls paid generators. `design-frameworks` is a separate adapter layer: it fits an
already-decided implementation to an existing design system without becoming a
method step or a review domain.

Core skills live in `humane/skills/<name>/SKILL.md`, craft skills in
`humane-craft/skills/<name>/SKILL.md`; the bundled agent is
`humane/agents/synthetic-respondent.md`. This guide and its ownership table
cover both plugins. Skill names are unique across them. A handoff or accept
entry that crosses plugins carries `plugin: <name>`, and graph tests enforce it.
Invoke craft skills as `humane-craft:<skill>`. The two plugins release in
lockstep. Bump `version` in `humane/.claude-plugin/plugin.json`,
`humane-craft/.claude-plugin/plugin.json`, both marketplace entries, and
`package.json` together when plugin users should receive an update,
and add the entry to `CHANGELOG.md` in the same commit — its "How to write an
entry" section owns the format (capability heading, numbered steps, `### Fixed`
lists, and what never gets documented).

## Rule ownership

Each rule lives in exactly one skill. Other skills reference it by skill name in
backticks and name only the handoff — never restate or override it.

| Skill | Owns |
| --- | --- |
| `using-humane` | Routing only: which skill owns a task, and what the declared graph says comes next. Owns the graph *keys* (`handoffs`/`accepts`/`orchestrates`) and their reader, `scripts/graph.py`, and the named flows in `references/flows.md`. Each flow step must run on a declared edge, enforced by `tests/test_flows.py`. Owns no method rules, and no edge — each skill declares its own. |
| `setup` | Environment and configuration: the settings table, its resolution order, dependency checks, and the install commands for each gap. Owns no method rules. |
| `jtbd` | The corpus: jobs, switch forces, ODI outcomes, evidence ledger, granularity and jargon gates. Every downstream claim cites it. |
| `persona-review` | Expert stakeholder critique of a **document** that is meant to be studied |
| `respondent-panel` | Gut reactions from strangers to a **user-facing artifact**, in isolated contexts. Never rewrites. |
| `data-visualisation` | Reader questions, quantitative comparisons, encodings, equivalent readings and verification of plotted values |
| `editorial-design` | Publication hierarchy, grids, pagination, reading order and adaptation across media |
| `photo-direction` | Photographic briefs, frame selection, crop and treatment proofs, and usage constraints |
| `art-direction` | Visual treatments of interfaces, data figures and publications, including composition, spacing and balance, visual hierarchy, colour intent, visual critique, extraction of reusable techniques from references and provisional screen-local studies. |
| `prototype` | Pre-system fidelity: the ASCII → SVG click-dummy → HTML ladder, the one-question rule, the self-containment contract, and the "what is fake" disclosure. Owns no token, no final wording, and never reviews its own output. |
| `design-frameworks` | Implementation fit: preset selection, native capability discovery, component/token/template mapping, guarded framework writes, and framework compliance. Owns no job, evidence, concept, prototype, token authorship, or product-review rule. |
| `design-tokens` | The token set: DTCG structure, resolution, CSS/DESIGN.md export, the brand block, and **all color measurement and remediation** (`tokens contrast`) |
| `type-specimen` | Typeface **selection**: the specimen page, its ten-slot copy contract, script and glyph coverage checks, and what a specimen may and may not conclude. Owns no token. |
| `layout-rules` | Structural and interaction defect classes for tool/dashboard UIs, and the de-slop avoid-list |
| `ux-writing` | The source wording of every user-facing string, and what each string must accomplish — including documentation prose (README, docs, release notes) |
| `typography` | English and Russian microtypography, protected pairs, punctuation/symbol cleanup, and separation of mechanical corrections from editorial choices |
| `semantic-micro-interactions` | Meaning and feedback channels of a bounded interface state transition, reduced/no-motion behavior, and input equivalents; no token authorship or audio assets |
| `narrative-scrollytelling` | Canonical narrative order, chapter/scroll mapping, sticky-stage boundaries, and linear, reduced-motion and no-JavaScript fallbacks |
| `sound-effects` | Optional audio generation, provider adapters, sound assets and receipts; playback consent, silent equivalence and rate-limiting guidance |
| `nielsen-heuristics` | Formal usability inspection against the 10 heuristics, with severity and evidence locators |
| `walkthrough` | Task completion — whether a specific person with a specific job can get through a specific interface. Also owns the **driven-mode procedure** (`references/driven.md`): browser tool ladder, device matrix, screenshot evidence contract, mode gate |
| `review` | Orchestration only: scope, mode, domain order, consolidation, coverage honesty, and the single final verdict. Owns no domain rules. |
| `before-after` | The felt transformation hypothesis and messaging grid; observed improvement requires separate evidence |
| `brandkit` | Identity **exploration** — competing directions for a brand that does not exist yet |
| `brand-illustrate` | Asset **production** under an existing token contract |

Cross-boundary cases, resolved:

- `art-direction` owns the expressive concept and comparison of treatments.
  `data-visualisation` checks quantitative fidelity, including alternate encodings.
  `editorial-design` carries a chosen idea into the reading sequence and medium.

- `art-direction` can explore an interface before shared tokens exist. A structural
  wireframe remains a `prototype` deliverable. Brand identity stays with
  `brandkit` and adoption, measurement and remediation with `design-tokens`.
- `prototype` drafts copy freely — buttons need words before `ux-writing` has
  run — but any string that outlives the prototype is handed to `ux-writing`,
  which owns it. `prototype` never mints a design value: token-faithful tier
  reads compiled `design-tokens` CSS or does not run, and a doubtful pairing is
  named for `tokens contrast`, never eyeballed. A prototype is reviewed by
  `respondent-panel`, `walkthrough`, and the rest as a first-class artifact —
  never by `prototype` itself.

- `prototype` owns the proposed structure; `design-frameworks` may fit a
  settled structure to the components and constraints an existing system
  actually exposes. A missing component is a reported conflict, not permission
  to change the job, hierarchy, or interaction model. The adapter may read
  native tokens but never takes token authorship or contrast remediation from
  `design-tokens`, and it hands the implemented result to `review` rather than
  reviewing its own work.

- `layout-rules` rule 12 states that text must clear the contrast bar;
  `design-tokens` owns measuring the pair and changing the color. A review that
  eyeballs contrast instead of running `tokens contrast` is doing it wrong.
- `ux-writing` owns what a string says; `layout-rules` owns whether the layout
  has room for it once translated, and how it renders. Several rules in the
  `layout-rules` file are wording rules by nature (5, 8, 9, 38 — summary lines,
  linking named entities, empty states, copy slop). They stay in that file
  because that is where the avoid-list lives, but **`ux-writing` owns them**:
  it performs the rewrite and reports the finding. A review that routes them to
  `layout-rules` reviews the same sentence twice under two owners.
- `ux-writing` owns wording; `typography` owns the mechanics of settled English
  or Russian text. Editorial alternatives remain proposals. `layout-rules`
  owns wrapping, measure, and truncation.
- `narrative-scrollytelling` owns story order and scroll mapping;
  `semantic-micro-interactions` owns bounded state feedback within a story.
  Optional semantic sound events hand to `sound-effects`; `walkthrough` verifies
  the implemented result. Neither motion nor audio may carry the only meaning.
- `nielsen-heuristics` judges whether the flow works; `layout-rules` judges
  whether the implementation contains known defect classes. An issue that is
  both is reported once, by the skill that owns the underlying rule.
- `respondent-panel` reports how copy lands; `ux-writing` performs the rewrite.
  Respondents never suggest alternatives — that is the point of them.
- `brandkit` runs before a token set exists and hands off into it;
  `brand-illustrate` runs after one exists and reads from it.
- `type-specimen` chooses a typeface and stops; `design-tokens` owns the family
  from the moment it becomes a token. The specimen page reports WCAG and APCA
  for the pair being previewed, but remediation is `tokens contrast` — a
  specimen that "fixes" a colour by eye has stepped over the line.
- `ux-writing` owns every string a specimen sets. `type-specimen` picks *which*
  strings prove something about a font and how long they must be; it never
  invents wording that the corpus or the product already has.
- `persona-review` and `respondent-panel` differ by artifact and by attention:
  a document studied by an expert vs. an artifact glanced at by a stranger.
- `nielsen-heuristics` inspects an interface against principles; `walkthrough`
  attempts a task on it. An interface can pass every heuristic and still be
  impossible to get through, and vice versa — run both, report each finding once
  under the skill that owns it.
- `walkthrough` owns *how* a live interface is driven — tool ladder, device
  tiers, screenshots (`references/driven.md`). `review` and
  `nielsen-heuristics` cite that file; a second driving procedure written
  anywhere else is a bug. What the mobile tier *finds* still routes to its
  owner: tap targets and horizontal scroll to `layout-rules`, contrast to
  `design-tokens`.
- `brand-illustrate` owns image-backend discovery. `brandkit` and
  `design-tokens generate` use the same logic through an identical vendored
  `image_backend.py`, because skills install independently and cannot import one
  another. Edit one copy, then copy it over the others;
  `tests/test_image_backend_vendored.py` fails while they differ.
- `review` never restates a rule. When it needs one, it names the owner. A rule
  written into `review` is a bug.
- `using-humane` names the next skill; it never performs its work. It also never
  holds the edge list — routes live in the frontmatter of the skills they
  connect, so a handoff is edited where the prose that describes it lives. A
  route written into `using-humane` instead of into a skill's frontmatter is a
  bug, and `tests/test_skill_graph.py` will not catch it.

## What we deliberately do not cover

Advanced type composition, animation-library implementation recipes, OKLCH
palette construction, and accessibility engineering depth are **not** in scope.
Humane owns text mechanics and semantic feedback/story contracts; when deeper
implementation craft matters, defer
to `interfaces` (`better-typography`, `better-ui`, `better-colors`,
`better-accessibility`, `better-layout`, `better-writing`) if installed, or to
`impeccable` for post-build polish. A review that cannot cover a domain says
**Not reviewed** and names what is missing; it never improvises the rules from
memory or claims holistic coverage it did not have.

For *which native web API* builds a pattern — dialogs, popovers, anchor
positioning, view transitions, scroll-driven animations, and their browser
fallbacks — `prototype`, `semantic-micro-interactions`,
`narrative-scrollytelling` and `design-frameworks` defer to
`modern-web-guidance` (the Chrome, Edge, Firefox and MDN teams' skill) when it
is installed. It is a companion, never a dependency: it needs Node and the
network, so no humane script calls it, and it is guidance for building, not a
review domain. Inside humane's scope the humane owner wins; colour and contrast
stay with `tokens contrast` whatever a companion guide suggests.

## Authoring conventions

- **Every skill announces itself.** One line after the H1 —
  `**Announce at start:** "I'm using the humane:<skill> skill to <purpose>."` —
  so the cycle narrates itself, matching the convention Superpowers established
  in the ecosystem.
- **Frontmatter `description` is the discovery surface.** One sentence on what
  the skill does, then "Use when…", then a `Triggers on …` keyword list. Update
  the triggers whenever scope changes.
- **Progressive disclosure.** `SKILL.md` is the entry point and should stay
  readable in one sitting; put recipes, lookup tables, and long-form depth in
  `references/*.md` and route to them from a Quick Reference table. Add a
  reference file only when it carries depth beyond the principle statements, not
  to restate them at length.
- **Prescribe exactly, and say why.** "Always `scale(0.96)`, never below `0.95`
  — anything lower reads as exaggerated" beats "use a subtle scale". Where a
  value is a heuristic rather than a requirement, name the escape condition.
- **Honesty guards are load-bearing.** Do not score what cannot be observed; do
  not attach confidence percentages to synthetic output; do not convert a
  verification gap into a finding; state the single-evaluator caveat where it
  applies. These are the reason to use these skills over an ad-hoc prompt.
- **Portability.** Core flows name no Claude-only tool — say "ask the user", not
  a tool name. Scripts are Python standard library only. Genuinely Claude Code
  specific capabilities go under a "**Claude Code extras:**" blockquote.
- **Conflict precedence**, everywhere: the user's explicit words > the skill's
  ruleset > the project's existing system > personal taste. Flag a conflict with
  an existing design system; never silently rewrite it.

## The shared review contract

Every skill that reviews rather than produces (`layout-rules`,
`nielsen-heuristics`, `ux-writing`, `typography`, `walkthrough`, and the critique mode of `art-direction`, plus the review
modes of `semantic-micro-interactions` and `narrative-scrollytelling`) ends with the same shape, so
`review` can consolidate them. When `review` orchestrates, the domain skills hand
it findings and coverage as specified in `review`. Its format, severity scale,
cap, and verdict apply:

1. **Findings** — one table: Severity | Location | Before | After | Why. One
   root cause is one row, listing every affected location. Cite
   `path/to/file:line` or the exact screen and element. Cap at 15 (5 for a quick
   pass) and never pad — no findings is a valid result. A skill may add columns
   **standalone** when it carries information no other domain has — `walkthrough`
   adds Step(s) and Question — provided it says so and drops them under `review`,
   whose format wins. It may never remove or rename one of the five.
2. **Considered but Rejected** — 2–5 real candidates inspected and not reported,
   with the reason. Not filler.
3. **Verification** — what was actually checked, and how. Anything unchecked is
   **Not verified**, never a finding.
4. **Verdict** — use the criteria in `review` (Output → Verdict) to select exactly one of `Block`, `Needs changes`, `Approve`.

Reviews are read-only unless the user also asked for the fixes to be applied.

`respondent-panel` and `before-after` are deliberately **exempt**: a panel is not
a vote and must not produce a verdict, and a transformation grid is a claim, not
an audit.

## Tests

The repo-level suite checks the frontmatter contract across every skill — YAML
that parses, `name` matching its directory, a `Triggers on` list, a description
under the ceiling, and no `/skill` invocations for skills that ship as
`humane:skill`. Run it after touching any `SKILL.md`, including the description.

```bash
python3 -m pytest tests/ -v

cd humane-craft/skills/type-specimen && PYTHONPATH=scripts python3 -m pytest tests/ -v
cd humane/skills/design-tokens && PYTHONPATH=scripts python3 -m pytest tests/ -v
cd humane-craft/skills/brand-illustrate && python3 -m unittest discover -s tests -v
cd humane/skills/jtbd && python3 -m pytest tests/ -v
```

For the consolidated skills, also run:

```bash
python3 -m unittest discover -s humane/skills/typography/tests -v
python3 humane/skills/semantic-micro-interactions/scripts/validate_map.py humane/skills/semantic-micro-interactions/templates/interaction-map.json
python3 humane/skills/narrative-scrollytelling/scripts/validate_map.py humane/skills/narrative-scrollytelling/templates/story-map.json
python3 humane/skills/design-frameworks/scripts/validate_fixtures.py
```

Provider tests must mock network access. A package check does not authorize paid
sound/image generation, playback, installations, or publication.

After committing a release, build the installable archive from committed source:

```bash
python3 scripts/package_release.py --ref HEAD --out-dir /tmp/humane-release
python3 scripts/package_release.py --ref HEAD --out-dir /tmp/humane-release --plugin humane-craft
```

The archive contains only the tracked plugin tree, with its manifest and skills
at the archive root. It excludes unrelated working-tree outputs. Inspect it and
its checksum before an authorized release upload.
