# Setup command catalog

## Discovery and diagnostic commands

```bash
scripts/humane_setup.py doctor          # read-only: config + every check + the fix for each gap
scripts/humane_setup.py config          # show resolved configuration and where each value came from
scripts/humane_setup.py config --set language=ru [--scope project]
scripts/humane_setup.py settings        # what each setting means
```

## Installation commands

```bash
scripts/humane_setup.py install                 # list the fixable gaps
scripts/humane_setup.py install "browser tool"  # run one, confirming first
scripts/humane_setup.py install --all --yes      # everything, no prompts
```

### Gap command map

| Gap | Command | Note |
| --- | --- | --- |
| `interfaces` | `/plugin marketplace add jakubkrehel/skills` then `/plugin install interfaces@interfaces` | **Claude Code only** — see below |
| `impeccable` | `/plugin install impeccable` | **Claude Code only** — see below |
| humane on another agent | `npx skills add glebis/humane-agentic-design` | **interactive** — four prompts: agents, scope, method, confirmation |
| humane in pi | `pi install git:github.com/glebis/humane-agentic-design` | one command, whole package; `pi list` confirms, `pi update` upgrades |
| image generator | install `gpt-image-2` or `nano-banana` into any skills dir | needs `OPENAI_API_KEY` or `GEMINI_API_KEY` |
| browser tool | `npm i -g agent-browser` | enables driven walkthroughs and the mobile device tier |
| token base | `tokens setup-edit ~/design-tokens/base.tokens.json` | runs the `design-tokens` questionnaire |
| task export | install the `linear` or `bd` CLI | or set `task_export=none` |

The companion plugin commands above are Claude Code only. On other hosts,
report unavailable companions and mark their review domains **Not reviewed**;
do not invent an installation command.
