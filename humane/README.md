# Humane — 21 design-method skills

This directory is the core plugin package. It contains the Claude plugin
manifest, 21 skills with their helpers and references, the optional Claude
synthetic-respondent agent, and the shared [agent guide](AGENTS.md). Brand and
asset skills (`brandkit`, `brand-illustrate`, `type-specimen`, `sound-effects`)
ship separately as [`humane-craft`](../humane-craft/README.md).

[Explore the skill map and art direction example](skills/art-direction/assets/overview.html).
Ask `art-direction` to critique a supplied design, extract a technique from
references, or compose alternatives on the current screen.

## Choose the work you need

- **Orient:** route ambiguous tasks with `using-humane`. It routes the task to a
  skill or one of six named flows. Run `setup` when something is missing.
- **Explain and publish:** `data-visualisation`, `editorial-design`.
- **Frame and explore:** `jtbd`, `prototype`, `art-direction`, `photo-direction`, `persona-review`, `respondent-panel`.
- **Set the system:** `design-tokens` (typeface, identity and assets: `humane-craft`).
- **Make and refine:** `design-frameworks`, `layout-rules`, `ux-writing`,
  `typography`, `semantic-micro-interactions`, `narrative-scrollytelling`.
- **Inspect and express:** `nielsen-heuristics`, `walkthrough`, `review`,
  `before-after`.

For new work, frame the job, prototype an open question, fit the surviving
structure to the system, and verify the important task. Ask for one skill to
get its result, or request a whole flow to continue through the applicable
handoffs. Each skill retains its own approval steps.

`ux-writing` owns wording; `typography` owns English/Russian mechanics.
`narrative-scrollytelling` owns story order and scroll mapping;
`semantic-micro-interactions` owns bounded state feedback. Optional sound hooks
hand to `humane-craft:sound-effects`. `design-frameworks` adapts a settled decision to a
native system and keeps framework compliance separate from product review.

`review` consolidates its domain passes, including typography where applicable,
and reports missing coverage. Dedicated interaction/story design is not silently
claimed as part of that review. `before-after` produces transformation hypotheses
and messaging; improvement still needs observed evidence. Synthetic reactions
are a rehearsal, not market research.

## Capabilities and limits

Run `setup` for configuration and diagnostics. Python helpers use the standard
library; image/sound providers, browser control, fonts, and isolated respondents
have their own runtime requirements. The sound provider needs an injected
`ELEVENLABS_API_KEY`; [secret handling](skills/setup/references/secrets.md)
keeps values out of source and generated receipts.

Claude-specific extras do not establish identical behavior in other hosts.
The package can be evaluated for OpenAI's skills-only conversion route, but a
ChatGPT listing and clean-host execution have not been verified by this release
consolidation. Local source changes do not update installed plugin copies.

See the [repository](https://github.com/glebis/humane-agentic-design) for install
instructions, changelog, and evaluations. The guide shipped here is authoritative
for ownership and contribution rules; no repository-external instruction file is
needed to resolve the review ownership map.
