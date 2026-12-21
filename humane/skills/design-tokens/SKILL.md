---
name: design-tokens
description: Sets up, validates, resolves, and exports design tokens per the DTCG (Design Tokens Community Group) Format Module 2025.10 standard, and owns all colour contrast measurement and remediation — every text/background pair on both APCA Lc and the WCAG ratio via `tokens contrast`, with a fix that moves OKLCH lightness only. Use when the user wants to define a design token set globally or per project, compile tokens to CSS variables, layer a project's tokens over a global brand base, check whether a palette is readable, or produce an on-brand context file for other generation skills. Triggers on "set up design tokens", "create a token set", "compile tokens to CSS", "design system variables", "brand tokens", "check contrast", "WCAG", "APCA", "is this text readable", "contrast audit", "why is this token this value", "token rationale", "design decisions", "проверь контраст".
handoffs:
  - to: brand-illustrate
    plugin: humane-craft
    when: a token set exists and assets must be produced under it
  - to: semantic-micro-interactions
    when: a token set exists and meaningful interface state changes need a bounded feedback contract under it
  - to: sound-effects
    plugin: humane-craft
    when: an interface needs a coherent sound palette that follows the established material vocabulary
accepts:
  - from: editorial-design
  - from: data-visualisation
  - from: art-direction
  - from: brandkit
    plugin: humane-craft
  - from: layout-rules
  - from: type-specimen
    plugin: humane-craft
  - from: walkthrough
  - from: prototype
  - from: before-after
---

# Design Tokens

**Announce at start:** "I'm using the humane:design-tokens skill to set up, resolve, and export this token set."

Manage [DTCG 2025.10](https://www.designtokens.org/tr/drafts/format/) design tokens
with a dependency-free Python core. v1 covers the deterministic spine: scaffold,
validate, merge (global base + project override), resolve aliases, and export CSS.

## Standard vs convention

- **Standard (DTCG):** `*.tokens.json`, `$value`/`$type`, whole-value `{alias}` references.
- **Skill convention (NOT DTCG):** global-base / project-override layering via `merge`,
  and theme-as-override-file. These are labelled in code; do not present them as standard.

## v1 scope

Supported `$type`: `color` (string values), `dimension`, `duration`, `fontFamily`,
`fontWeight`, `number`, `typography`, `shadow`. Outputs: CSS custom properties, a
Google-Labs **DESIGN.md** (alpha), a standalone HTML preview, and **generation
prompts** (gpt-image-2 / nano-banana CLI lines + a `/tufte-report` theme) via the
prompt door. CSS **import**
covers color/dimension/duration/fontFamily/number; composite values (box-shadow,
gradients, multi-part typography) are skipped and reported. Not in v1: JSON Pointer
`$ref`, `$root`, structured color objects, name-restriction enforcement, Style
Dictionary, Figma/Pencil importers, share bundles, `skillify` (see the phased spec).

## Quick reference

| Topic | Read |
| --- | --- |
| Command catalog and invocation model | `references/commands.md` |

## Commands

The command catalog lives in `references/commands.md`.

## Contrast

DTCG stores colors, not relationships — nothing in the standard says which token
is text and which is the surface behind it. `contrast` adds that layer as a
SKILL CONVENTION and makes it executable, so a token set cannot compile with an
unreadable role pair.

Two scales, both reported:

| Scale | Body text | Non-body (links, icons, badges, large text) |
| --- | --- | --- |
| **APCA Lc** (W3C draft, algorithm 0.1.9) | \|Lc\| ≥ 75 | \|Lc\| ≥ 60 |
| **WCAG 2.x ratio** | 4.5:1 | 3:1 |

`--standard both` (the default) requires clearing both. They genuinely disagree:
`#747474` on white is 4.67:1 (passes WCAG AA) but Lc 72.5 (fails APCA). APCA is
the better predictor of perceived readability; WCAG is the one auditors ask for.
Reporting both, and letting the caller pick which gates, is the honest split.

**Fixes move lightness only.** The suggestion walks OKLCH `L` away from the
background until the pair clears, keeping `C` and `H` — so the brand hue
survives the fix. When no lightness on that axis clears the bar, no fix is
offered: chroma or the background has to move, and that is a design decision,
not a mechanical one.

**Unparseable colors are reported, never failed.** `var(--x)`, `currentColor`, a
gradient, or any value carrying alpha (contrast depends on what is behind it) is
listed as *not measured*. A verification gap is not a finding.

**Palette ramp steps are skipped.** A trailing numeric step (`ink-950`,
`amber-500`) marks a swatch, not a role assignment — `ink-950` is a color that
happens to contain "ink"; `text` is the token that says where ink goes. Pairing
ramp steps produced confident nonsense on real sets, so roles are read from
semantic names only.

**Two names resolving to the same value fail.** A declared foreground and
background that carry one color is invisible text — Lc 0 at 1.0:1 — and the
worst thing this command could do is call it a benign alias and exit 0. It is
reported as the most severe failure there is, with no proposed fix: no
lightness move on the foreground repairs a pair that is wrong in itself.
Two *unrelated* neutrals sharing a hex are still listed, but they only reach
the gate when the set declares them as a pair.

### Declaring the pairs that actually meet

Name inference cannot know intent. Our own set defines `paper-50` — a *warm
paper surface for printed / risograph contexts* — which reads as a background by
name but never sits behind screen text. Declare the real pairs to fix this
permanently (SKILL CONVENTION, at the token-file root):

```json
"$extensions": {
  "community.design-tokens.contrast": {
    "pairs": [["text", "background"], ["muted", "background"], ["on-primary", "primary"]],
    "exclude": ["surface", "accent"]
  }
}
```

- **`pairs`** — when present, these are measured and nothing else. Each entry is
  `[foreground, background]`, optionally
  `[foreground, background, "body"|"non-body"|"graphic"]`.
  Names resolve as a full path (`color.text`), a flat name (`brand-primary`), a
  bare final segment (`primary`), or a role. Where a short name is ambiguous
  across groups, a candidate in the **same group** wins — so
  `color.brand.on-primary` pairs with `color.brand.primary`, never with a
  `color.chart.primary` that merely shares the leaf.
- **`exclude`** — tokens never paired in either position; applies whether pairs
  are declared or inferred.
- **`pairs: []`** measures **nothing**. An empty list is a declaration that no
  pair meets, not an absent declaration — it does not fall back to inference.
- Absent entirely, pairs are inferred from roles, so existing sets keep working.
- **A name that resolves to no token is reported, never dropped.** A typo in a
  declared pair prints under *named in the contrast declaration but not found*
  and exits non-zero. Silence there would leave the gate green over exactly the
  pair you asked it to check. The same applies to an unknown level.

**Levels.** `body` (Lc 75 / 4.5:1) is text read in quantity; `non-body`
(Lc 60 / 3:1) covers links, icons, badges, and large display text; `graphic`
(Lc 45 / 3:1) is color that is **never** text — a fill, a rule, a chart mark.
`graphic` must be declared, per pair or via `--level graphic`: inference never
assigns it, because a token's name cannot tell you whether it is painted as
type. An `on-X` token is always measured as `body` — it is ink by definition,
whichever fill it names.

### Gating

- `validate <file>` and `use` print failures as `warning:` lines — advisory, exit 0.
- `validate <file> --strict` promotes them to **errors** (exit 1), so CI can gate on them.
- `contrast <file>` exits 1 on any failure by itself.

### Themes

A token file is one theme (the convention is one override file per theme, merged
before use). So run `contrast` **after** the merge, once per theme — a palette
verified only in light mode is a palette half-verified.

Under `humane:review`, hand over the command and measured pairs for each
theme, any failures, and the requested pairs or themes still unmeasured.

## Brand-style extensions ($extensions)

SKILL CONVENTION: a `$extensions["community.design-tokens.brand"]` block at the token-file root (`mood` adjectives, `imageryStyle`/`voice` prose, `subjects`, `avoid`, `negativePrompt`) feeds the prompt door: mood/imageryStyle join the brand clause, `avoid` becomes DON'T lines, `negativePrompt` an "Avoid:" tail. See `templates/brand-extensions.example.json` (worked ai-design example). Fidelity tests (`references/prompt-fidelity-notes.md`): art-direction **prose** with hexes + color words beats both the bare comma-clause and strict constraint blocks (which are unreliable on Nano Banana); provider capabilities in `references/providers.md`.

The block is technically optional in DTCG, but leaving it out makes the **art-direction contract silent**: palette and type say nothing about illustration style, so every downstream generator (`brand-illustrate`, the prompt door) has to guess or ask. Treat it as a first-class part of setup, not an afterthought — author it during `setup-edit`, and `validate`/`use` will **warn** (never fail) when it or `imageryStyle` is missing.

### Authoring the brand block (questionnaire)

After scaffolding a set (`setup-edit`), or when editing a set whose validate/​use output warns that the block is missing, walk the user through these questions **one at a time**. Use a structured multiple-choice question tool when the agent has one; fall back to a plain numbered question otherwise. Write the answers into `$extensions["community.design-tokens.brand"]`.

> **Claude Code extras:** use `AskUserQuestion` for the pick-one/pick-many steps (imageryStyle direction, mood adjectives) so the options render as chips. On other agents, list them as plain text and read the reply back.

1. **imageryStyle** *(load-bearing — never skip)*. "What visual language should on-brand imagery use?" Offer concrete directions, let the user pick one or describe their own:
   - **flat-geometric** — flat vector, geometric shapes, dot-grid/stipple textures, code-native
   - **technical-line** — thin-line technical/blueprint drawing, engineering diagram feel
   - **risograph** — textured print, limited flat inks, grain, zine aesthetic
   - **painterly** — brush/ink or gouache, organic, hand-made
   - **photographic** — real photography, lighting/lens language
   - **3D-sculptural** — rendered forms, material and depth
   - **Other** — the user's own prose (capture verbatim)
   Store as a short prose sentence (e.g. "flat vector illustration with dot-grid textures; no photorealism"), not just the keyword — fidelity tests show prose beats a bare tag.
2. **mood** — "Two to four adjectives for how the brand should feel." (e.g. precise, editorial, calm.) Store as a list.
3. **avoid** — "Anything specific this brand must never show?" Brand-specific negatives (stock-photo people, glossy 3D blobs, lens flares). Store as a list; these become DON'T lines. (The generic de-slop negatives are added downstream by `brand-illustrate`, so don't restate them here.)

Optionally capture `voice`, `subjects`, and a terse `negativePrompt` tail when the user offers them. Confirm existing values on edit rather than re-asking from scratch.

## Token rationale: why a value is what it is

A token file keeps `32px` and forgets why it was not `24px`, and when it may
be broken. Without the reason, nobody extends the set faithfully, human or
agent. SKILL CONVENTION, on any token node:

```json
"gutter": {
  "$value": "32px",
  "$extensions": {
    "community.design-tokens.rationale": {
      "why": "one gutter that still reads as separation at 360px",
      "range": ["24px", "40px"],
      "except": ["dense data tables use space.sm"],
      "approved": {"by": "design lead", "date": "2026-12-03"}
    }
  }
}
```

- **`why`** is required once the block exists; the rest is optional.
  Rationale itself is optional, so its absence is never reported.
- **Record it when a value was argued for**, not for every token. A rationale
  that restates the value ("8px because 8px") is noise.
- `validate` and `use` **warn, never fail**, when a block has no `why`, a
  `range` that is not `[min, max]`, or a value outside its own range.
- **A unit mismatch is not a violation.** A `2rem` value against a `px` range,
  or a `clamp()` value, is reported as *not checked (unmeasured)*: converting
  needs a root size the file does not declare, and a guessed conversion would
  turn a verification gap into a finding.
- An alias carries its own rationale, never its target's.
- DESIGN.md renders every block with a `why` as a **Decisions** table, so an
  agent reading it knows what may move and what may not.

Change the value outside its range only with a new `why`. An agent that
needs to break a recorded decision says so and asks; it does not widen the
range to make the warning go away.

## Previews, extraction, prompts, and DESIGN.md

Four outputs beyond the token set itself. The procedures are in
`references/outputs.md`:

| Need | Command family | Note |
| --- | --- | --- |
| See the tokens rendered | `tokens serve` (default for previews) | Served on localhost, not opened as a `file://` page |
| Start from a live site | fetch or compute the CSS, then `tokens import <css>` | Extracted values are hand-curated into roles and validated before they count as a token set |
| Feed an image generator | `tokens prompt` / `tokens generate` | Generation discovers backends through the vendored `image_backend.py`; asset batches belong to `humane-craft:brand-illustrate` |
| Hand the system to agents | `tokens design-md` | A compiled render of the token set, regenerated rather than hand-edited |

## Storage convention

Token files are **canonical source — keep them visible and committed, never in a
hidden dotdir** (a leading dot reads as ignorable tool state; Style Dictionary uses
`tokens/`, DESIGN.md lives at repo root, DTCG mandates the extension but no path).

- Global sets: `~/design-tokens/<set>/base.tokens.json` (a shared, user-level location outside any project — put your agent's config dir here if it has one)
- Project, single set: `<project>/design.tokens.json` + `<project>/DESIGN.md` at root
- Project, multi-scope: `<project>/tokens/base.tokens.json` + `<project>/tokens/<name>.tokens.json`
- Multiple themes (light/dark): keep one override file per theme and merge it before `use`.
- Reserve a dotdir, if any, only for *generated* output (`tokens.css`, `preview.html`).

## Tests

`cd design-tokens && PYTHONPATH=scripts python3 -m pytest tests/ -v`
