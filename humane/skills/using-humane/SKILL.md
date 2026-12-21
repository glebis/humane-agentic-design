---
name: using-humane
description: Route a design task to the right humane skill, and after any humane skill finishes, name the next one from the declared handoff graph instead of guessing. Reads the `handoffs:` / `accepts:` / `orchestrates:` keys in each skill's frontmatter, so the route is data, not recollection. Use at the start of design work when it is not obvious which skill owns the task, and at the end of any humane skill to find what it hands to. Not for non-design work. Triggers on where do I start, which humane skill, what comes next, what should I run after, humane cycle, design cycle order, "I finished the jtbd interview now what", "какой скилл дальше".
accepts:
  - from: setup
---

# Using humane

**Announce at start:** "I'm using the humane:using-humane skill to route this to the skill that owns it."

## Scope

This skill routes design work. It does **not** claim authority over unrelated
tasks — a bug fix, a deploy, or a shell question has no humane owner, and
routing one here is a false positive. If nothing below matches, say so and move
on rather than stretching a design skill over a non-design task.

## The questions it answers

**"Where do I start?"** — first check whether the request matches a named flow
(below). If none does, match it to an entry point (the table after that).

**"I just finished X, what now?"** — do not recall the cycle from memory. Ask
the graph. `<this-skill>` is the directory holding this SKILL.md. The script
finds the other skills from its own location, so it runs from any working
directory:

```bash
python3 <this-skill>/scripts/graph.py --from layout-rules   # what it hands to, and when
python3 <this-skill>/scripts/graph.py --to ux-writing       # who hands in here, and when
python3 <this-skill>/scripts/graph.py                       # the whole graph
python3 <this-skill>/scripts/graph.py --mermaid             # the graph as a diagram
```

The script is stdlib-only and has no dependencies.

## Named flows

Six sequences for common jobs live in `references/flows.md`, each with a
trigger, steps, entry artifact and exit artifact. When a flow matches, name
its steps and intended result. For a request to choose a route, stop after
the recommendation. For a request to do the work, start with the step that
matches the request and follow the handoff rules below.

| Flow | Starts with |
| --- | --- |
| F1 Fix one bad screen fast | `humane:review`, with permission to fix |
| F2 Redesign an existing screen | `humane:review` of the current screen |
| F3 Ship a landing page | `humane:jtbd` |
| F4 Localize to Russian | `humane:ux-writing` on the source strings |
| F5 Audit a competitor | `humane:walkthrough` on their product |
| F6 Evaluate after launch | `humane:jtbd` mining post-release evidence |

Steps marked `[gap: …]` in a flow have no humane owner. Say so when the flow
reaches one, rather than improvising it.

## Entry points

| The user says | Start with | Not with |
| --- | --- | --- |
| "something's missing / nothing works / fresh machine" | `humane:setup` | anything else — it diagnoses first |
| "what should I build", "what are people hiring this for" | `humane:jtbd` | a review skill; there is nothing to review yet |
| "mock this up", "show me the flow", "wireframe this" | `humane:prototype` | `humane:design-tokens` — the structure is not settled yet |
| "choose a photo", "brief a shoot", "crop this portrait" | `humane:photo-direction` | `humane:art-direction` handles the surrounding composition |
| "plot these data", "which chart explains this comparison?" | `humane:data-visualisation` | `humane:art-direction` — the encoding is open |
| "lay out this report", "adapt it to a poster or slide" | `humane:editorial-design` | `humane:layout-rules` — this is a publication |
| "compare visual concepts for this article or chart" | `humane:art-direction` | `humane:editorial-design` — choose the concept before adaptation |
| "critique this composition", "what should I change visually?", "extract rules, tokens and code from these references" | `humane:art-direction` | `humane:review` — reserve it for a broader audit |
| "make this screen feel designed", "explore visual directions", "bring back colour", "style a finished interface without tokens" | `humane:art-direction` | `humane:prototype` — appearance is the open question |
| "implement this with Astryx", "fit this to our design system" | `humane:design-frameworks` | `humane:prototype` — use the adapter after the product decision is settled enough to fit |
| "we need a brand / an identity" | `humane-craft:brandkit` | `humane:design-tokens` — the tokens do not exist yet |
| "set up tokens", "compile to CSS", "check contrast" | `humane:design-tokens` | `humane:layout-rules`, which only flags the pair |
| "pick a font", "does this font have Cyrillic" | `humane-craft:type-specimen` | `humane:design-tokens`, until a family is chosen |
| "generate on-brand images" | `humane-craft:brand-illustrate` | `humane-craft:brandkit`, which explores rather than produces |
| "what should this button say", "rewrite this error" | `humane:ux-writing` | — |
| "polish this text", "fix typography", "add nonbreaking spaces" | `humane:typography` | `humane:ux-writing` if the wording itself is still open |
| "add meaningful feedback", "design this micro-interaction", "make this state change satisfying" | `humane:semantic-micro-interactions` | `humane-craft:sound-effects`, which owns audio assets rather than the interaction meaning |
| "turn these ideas into a scroll story", "build a scrollytelling sequence" | `humane:narrative-scrollytelling` | `humane:semantic-micro-interactions`, which owns bounded component feedback rather than narrative order |
| "generate UI sounds", "make a feedback sound palette" | `humane-craft:sound-effects` | `humane:semantic-micro-interactions` when the state-change meaning is still open |
| "how does this land", "test this tagline" | `humane:respondent-panel` | `humane:persona-review` — strangers, not experts |
| "review this PRD as an engineer / investor" | `humane:persona-review` | `humane:respondent-panel` — experts, not strangers |
| "review this UI", "check this dashboard", "usability audit", "audit this screen" | `humane:review` | a single domain skill — `review` picks the domains and marks what it cannot cover |
| "check this against the avoid-list", "layout-rules pass" | `humane:layout-rules` | `humane:review`, when the user wants a verdict rather than one ruleset |
| "heuristic evaluation", "Nielsen heuristics" | `humane:nielsen-heuristics` | `humane:review`, when the request is a general audit |
| "can someone actually complete this", "test this flow" | `humane:walkthrough` | `humane:nielsen-heuristics` — attempt, not inspect |
| "what's the transformation" | `humane:before-after` | — |
| "review this properly", "full review", "holistic audit" | `humane:review` | any single domain skill |

**Every general review request goes to `humane:review`.** The domain skills are
reached when the user names one, or when `review` runs it. `review` is the one
skill allowed to run several domains and consolidate them into a single verdict.
When more than one row matches, `humane:review` wins. When the user names a
skill explicitly, their words win over this table.

## What the graph keys mean

Three keys, three different relationships. Do not collapse them.

- **`handoffs:`** — a peer route across an ownership boundary, with the `when:`
  that opens it. `humane:layout-rules` hands a contrast pair to
  `humane:design-tokens` because it does not own the fix.
- **`accepts:`** — the receiving skill's acknowledgement of that route. Every
  handoff has one; the repo's test suite fails the build if it does not.
- **`orchestrates:`** — a call, not a handoff. `humane:review` runs its domain
  skills and consolidates their findings. No reciprocity is owed, and the
  domain skills are unaware of it.

Cycles are legal and deliberate. `humane:ux-writing` and
`humane:respondent-panel` route both ways: writing hands copy out for reactions,
reactions hand the rewrite back.

## Honesty guards

- **Check the handoff condition.** Follow an edge only when its `when:` applies.
  For example, a `humane:layout-rules` pass hands a pair to
  `humane:design-tokens` only if it finds a contrast issue. Check this even
  inside a named flow.
- **Follow the requested scope.** When the user requests a whole flow or
  approves a proposed sequence, carry the result into each applicable step
  without asking again at routine handoffs. When they request one skill,
  deliver its result and offer any applicable follow-up. Ask before extending
  the agreed scope or choosing between routes that would change the result.
- **Keep the receiving skill's approvals.** For example, `respondent-panel`
  asks about the proposed panel. A request to review authorizes inspection;
  applying fixes or taking external actions requires the user's permission
  for that action.
- **The graph is not coverage.** Following every edge is not a full review, and
  saying "I ran the cycle" is only true for the skills that actually ran. Name
  the ones that did not.
- **Never invent an edge.** If `scripts/graph.py` shows no route, there is no
  route. Add one to the frontmatter — on both sides — rather than improvising it
  in conversation.

> **Claude Code extras:** the skills are invoked as `humane:<skill>`. Announce
> each one as it starts, so a multi-skill cycle narrates itself.

> **In pi:** there is no namespace prefix, so invoke a skill by its bare name —
> `/skill:jtbd` rather than `/skill:humane:jtbd`. Keep announcing each one as it
> starts. Install the whole package with
> `pi install git:github.com/glebis/humane-agentic-design`.
