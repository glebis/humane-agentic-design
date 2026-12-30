# Humane Agentic Design

**Design interfaces and publications with your agent.** Start with a task, compare alternatives and check the result against the evidence.

[Install Humane](#install-and-host-support) · [Browse 25 skills](https://humane.salient.community/skills/) · [Release notes](CHANGELOG.md)

By [Gleb Kalinin](https://glebkalinin.com/) · [Work with me](https://glebkalinin.com/#consulting) · [Buy me a coffee](https://ko-fi.com/kalinin)

![Humane Agentic Design — a design-method cycle](assets/hero.png)

Humane packages discovery, prototyping, design constraints, and review as skills
an agent can use when the task needs them. It includes executable tools for
tokens, contrast, typography, interaction maps, and story maps. It is not a UI
framework or an automatic workflow engine. The person supplies context and
judgment; the agent produces artifacts and records what it actually checked.

[Open the interactive skill map and art direction example](humane/skills/art-direction/assets/overview.html)
locally. Compare two workshop listings and inspect the rule and CSS behind them.
The [reference atlas](outputs/reference-atlas/index.html) includes seven more
interactive studies with source images, draft tokens and standalone examples.

## Start with the task

**Unsure where to start?** Use `using-humane`. Describe the task, and it names the
skill or named flow that owns it, such as "fix one bad screen" or "ship a
landing page". If a skill reports something missing, run `setup`, which
lists missing tools and explains how to add them.

For a new idea, capture the job with `jtbd`, name an open question, and use
`prototype` to answer it at a useful fidelity. Reuse the existing design system,
or establish one with `design-tokens`; use `design-frameworks` when fitting the
result to an existing component system. Apply `layout-rules` and `ux-writing`,
then polish settled English or Russian text with `typography`.

Add `semantic-micro-interactions` for bounded state feedback,
`narrative-scrollytelling` for an ordered scroll story, and `sound-effects` only
when optional audio serves a clear purpose. `walkthrough` attempts the task;
`review` consolidates domain findings and coverage into one verdict.

You can ask for one skill or a whole flow. A single-skill request ends with
its result and any suggested follow-up. If you request or accept a flow,
the agent continues through the steps whose conditions apply. Each skill
still asks for the decisions it needs, such as approval of a proposed panel.

`before-after` expresses a transformation hypothesis or messaging grid. It is
not proof of observed improvement. Synthetic personas and respondents can expose
questions to investigate; they do not replace research with real people.

## From data to a publication

Try “Which two planets are closest in diameter? Does the answer change
when we divide each difference by the smaller diameter?” Give [data-visualisation](humane/skills/data-visualisation/SKILL.md)
the source table. Pass the resulting figure and calculation to
[editorial-design](humane/skills/editorial-design/SKILL.md) for a handout,
poster or projection. Start with editorial design directly for a text-led piece.

## Art direction

Use [`humane:art-direction`](humane/skills/art-direction/SKILL.md) when you
know the reader’s task and want to decide what people see first.

- **Compare** visual concepts for a figure, publication or interface. Inspect
  equal-size alternatives before adapting a chosen direction across media.

- **Critique** a screenshot or working screen. Get a reading of the visual
  hierarchy, what to keep and which change to try first.
- **Extract** a technique from references. Get a repeatable rule, a case
  where it breaks, and a working example with draft tokens and code.
- **Choose a photograph** with [photo-direction](humane/skills/photo-direction/SKILL.md). Give it a contact sheet and the intended placements. Ask which frame works for both a wide cover and a portrait crop, and what permissions still need checking.

### Astra 6.3 · Can you see a late snare hit with the sound off?

In a video study for Astra 6.3, one snare hit in the THUMP drum machine
moves from step 5 to step 6. At 120 BPM, that sixteenth-note shift lasts
125 ms, or three frames at 24 fps.

The grid shows **which step changed**. Two waveforms on a shared time axis
show **how late the hit lands**. A circle shows **where the beat falls in
the loop**. Each view answers a different question about the same edit.

Try [Keep a common clock](outputs/reference-atlas/index.html#cell) in the
reference atlas. Shift the second take and watch which marks still line up.
The [interactive skill map](humane/skills/art-direction/assets/overview.html)
shows how the same approach applies to a workshop programme. Open both HTML
files locally after cloning the repository.

## The skills

humane ships as two plugins from one marketplace. **`humane`** is the method:
21 skills that run without any paid provider. **`humane-craft`** adds brand and
asset production. It needs the core plugin and is the only part that calls
image or audio generators.

### `humane` — the core method (21)

| Skill | Owns |
| --- | --- |
| `using-humane` | Task routing and the declared handoff graph |
| `setup` | Configuration, dependency checks, artifact paths, and copy-drift diagnosis |
| `jtbd` | Jobs, switching forces, outcomes, and the evidence corpus |
| `prototype` | A cheap artifact answering an open design question |
| `data-visualisation` | Reader questions, quantitative comparisons, encodings, equivalent readings and verification of plotted values |
| `editorial-design` | Publication hierarchy, grids, pagination, reading order and adaptation across media |
| `photo-direction` | Select a photograph, brief a shoot and check crops and usage rights |
| `art-direction` | [Visual critique](humane/skills/art-direction/references/critique.md), [reference extraction](humane/skills/art-direction/references/extract.md), composition and colour studies |
| `persona-review` | Synthetic stakeholder objections to a document |
| `respondent-panel` | Isolated synthetic reactions to a user-facing artifact |
| `design-tokens` | Token validation, aliases, CSS/brand exports, and measured contrast |
| `layout-rules` | Structural and interaction defects in tool/dashboard interfaces |
| `ux-writing` | The wording of interface strings and documentation |
| `typography` | English/Russian text mechanics, with editorial changes kept separate |
| `semantic-micro-interactions` | Meaningful feedback for bounded state transitions |
| `narrative-scrollytelling` | Story order, scroll mapping, and readable linear fallbacks |
| `nielsen-heuristics` | Evidence-located usability inspection |
| `walkthrough` | Attempting a task, including unhappy paths and capability limits |
| `review` | Domain orchestration, coverage, deduplication, and one verdict |
| `before-after` | Felt transformation hypotheses and messaging grids |
| `design-frameworks` | Native framework discovery, fit plans, and separate compliance checks |

### `humane-craft` — brand and assets (4)

| Skill | Owns |
| --- | --- |
| `type-specimen` | Typeface comparison using actual product copy |
| `sound-effects` | Optional sound palettes, provider adapters, and generation receipts |
| `brandkit` | Exploring identity directions before the token contract is settled |
| `brand-illustrate` | Image batches under an existing token/brand contract |

A core skill can offer a craft skill as its next step; for example,
`design-tokens` offers `brand-illustrate` once a token set exists. Without
`humane-craft` installed, that route ends there, and `using-humane`'s graph says
so.

## Install and host support

Choose one installation method for your host. Check the [manifest](package.json) for the current version.

### pi

```text
pi install git:github.com/glebis/humane-agentic-design
```

Use `pi list` to confirm the install and `pi update` to move to a newer tag. The
package root is the repository root, because a pi `git:` source names a
repository rather than a directory inside it; `package.json` points at
`humane/skills/` and `humane-craft/skills/` from there, so pi installs both
parts at once. Invoke any skill by name, for example `/skill:jtbd`.

Pi keeps the first skill it discovers for a given name and warns rather than
failing, so a skill of the same name in a user or project directory shadows the
packaged one. If a name resolves to an older copy, check `~/.agents/skills/`,
`~/.pi/agent/skills/`, and the project's `.agents/skills/` for a duplicate.

### Claude Code

```text
/plugin marketplace add glebis/humane-agentic-design
/plugin install humane@humane-agentic-design
/plugin install humane-craft@humane-agentic-design   # optional: brand and assets
```

Invoke core skills as `humane:<skill>` and craft skills as
`humane-craft:<skill>`, for example `humane-craft:brandkit`. Upgrading from
0.28 or earlier: the four craft skills are no longer in `humane`, so install
`humane-craft` to keep them. These commands use the published
repository, so unpublished local additions are not included until released.

### Codex and other Agent Skills hosts

```text
npx skills add glebis/humane-agentic-design
```

Choose the scope and installation method deliberately. To work with this local
version, point the host at `humane/skills/` (and `humane-craft/skills/` for the
craft skills) or install from the local checkout
using that host's supported mechanism. Keep required scripts and references
with each skill; some workflows also read sibling skills in the complete pack.
In Codex, use the skill selector or `$<skill>`; other hosts determine invocation.

The pi package in the same repository also works for any host that reads a
`skills/` directory, but only pi reads the `pi` key in `package.json`; on other
hosts point the loader at `humane/skills/` explicitly.

### ChatGPT

OpenAI documents a [skills-only plugin conversion path](https://developers.openai.com/plugins/guides/submit-claude-plugin).
`humane/` is the candidate package root. This repository does not establish a
published ChatGPT listing or a verified ChatGPT installation. Conversion and
fresh-environment testing remain separate release steps.

Instructions are portable; execution capabilities differ. Python helpers use
the standard library. Browser checks require a browser tool. Image generation
requires an optional backend; the initial sound provider requires ElevenLabs
access and a process-injected key. Typeface previews may load Google Fonts.
Isolated synthetic panels require separate contexts. Missing capabilities must
be reported rather than silently treated as successful checks.

## Integration support

Humane is open source. Gleb Kalinin offers paid integration support for
individuals and teams who want to use Humane in their own design workflow.
He can help you set up the skills in the tools you already use and run a real
design task together, so you have a workflow you can repeat on your own.

[Book a call with Gleb](https://cal.com/kalinin/30min).

## Evidence and maintenance

The [evaluation harness](evals/README.md) tests limited, machine-checkable parts
of the method. It does not establish whole-method superiority or universal host
compatibility. A review verdict applies only to the inspected scope.

The [packaged agent guide](humane/AGENTS.md) is the source of truth for ownership,
authoring, and validation. Root `AGENTS.md` and `CLAUDE.md` both load it.
The [changelog](CHANGELOG.md) records capabilities and package versions.

The method is also taught at the [Agentic Design Lab](https://ai-design.salient.community/).
See that site for current cohort details.

MIT © Gleb Kalinin

## Related projects

[Agentic Research Toolkit](https://github.com/glebis/agentic-research-toolkit) · [ChatGPT Astra Skills](https://github.com/glebis/chatgpt-astra-skills) · [Astra Visualisation Workshop](https://github.com/glebis/astra-visualisation-workshop)
