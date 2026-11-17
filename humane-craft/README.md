# humane-craft — brand and asset skills

Four skills that turn a humane project into brand material: identity
directions, illustration batches, typeface specimens, and optional UI sound.
They are the part of humane that calls paid image and audio generators, so they
ship separately from the core method.

**Requires the core `humane` plugin.** These skills read the core's token set
and settings, and three hand their result back to a core skill: a winning
direction or a chosen typeface becomes part of the token set in
`humane:design-tokens`, and a sound palette is checked by `humane:walkthrough`.

| Skill | Owns |
| --- | --- |
| `brandkit` | Exploring identity directions before the token contract is settled |
| `brand-illustrate` | Image batches under an existing token/brand contract |
| `type-specimen` | Typeface comparison using actual product copy |
| `sound-effects` | Optional sound palettes, provider adapters, and generation receipts |

## Install

```text
/plugin marketplace add glebis/humane-agentic-design
/plugin install humane@humane-agentic-design
/plugin install humane-craft@humane-agentic-design
```

Invoke skills as `humane-craft:<skill>`, for example `humane-craft:brandkit`.
In pi, `pi install git:github.com/glebis/humane-agentic-design` installs both
plugins, and skills are invoked by bare name.

## What it needs

- An image backend for `brandkit` boards and `brand-illustrate` batches:
  `gpt-image-2` or `nano-banana`. Without one, `brand-illustrate` still writes
  every prompt to `prompts.md`. Run `humane:setup` to see what is found.
- `ELEVENLABS_API_KEY` for `sound-effects` generation. The skill never stores
  or prints the key.

Rule ownership for these skills is defined in the core plugin's
[agent guide](../humane/AGENTS.md), which covers both plugins.
