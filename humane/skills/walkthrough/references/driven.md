# Driven mode — the procedure

This file is the single standard for driving a real interface during a
walkthrough. `review` and `nielsen-heuristics` cite it instead of describing
their own driving procedure; the viewport matrix and the evidence contract
below are the same in all three.

## The tool ladder

Resolve the browser tool in this order and **name the rung you are on** in the
output. Try opening the target in a dedicated session. If a browser cannot
start or its profile is busy, use the next available rung and record the
limitation. Leave other people's sessions running.

1. **`agent-browser` CLI** (default) — a plain command-line tool, callable from
   any agent's shell. Install: `npm i -g agent-browser`. Headless by default.
2. **Playwright MCP** — when the host provides it and the CLI is unavailable. MCP-capable hosts only.
3. **The host's own browser tools** — whatever the agent ships. Usually no
   device emulation; see the degraded matrix below.
4. **The user drives** — ask them to perform each step and describe or
   screenshot what happened. Record that evidence is second-hand.

> **Claude Code extras:** an authenticated session in the user's real,
> logged-in browser (a live dashboard behind a login) is the one case where the
> Claude-in-Chrome extension beats every rung above. Use it for that case only,
> with the user's confirmation, and say so in the basis.

For the CLI, choose one unused session name for each device tier. Pass it
explicitly on every command, including navigation, actions, screenshots and
log reads. In these examples, set `walk_session` to that name in each shell
invocation. Open the target with `agent-browser --session "$walk_session" open "$target_url"`.

## The device matrix

Emulate devices, not just widths — a narrow window has desktop UA, mouse
hover, and DPR 1, so it cannot surface touch-target or hover-dependency
breaks. With `agent-browser`:

| Tier | Command | When |
| --- | --- | --- |
| **Mobile** | `agent-browser --session "$walk_session" set device "iPhone 14"` | **Mandatory** whenever the walk feeds a `review` full-mode pass, and whenever the corpus actor's entry state names a phone |
| **Desktop** | `agent-browser --session "$walk_session" set viewport 1440 900` | Always |
| Tablet | `agent-browser --session "$walk_session" set device "iPad"` | Only when the product targets tablets — do not claim a tier you did not walk |

On a rung without device emulation, the degraded substitute is a bare
390×844 viewport — usable, but findings that depend on touch, UA, or DPR are
**Not verified** at that tier, and the report must say the emulation was
partial. Never present a resized desktop window as a device pass.

A finding is observed **at a tier**. Every finding names the tier(s) it was
seen on; a break that exists only on mobile is a mobile finding, not a
general one.

## The evidence contract

Capture one screenshot per step and device tier before moving to the next
step. Use the walkthrough directory that `setup` resolves for the project
under review (`references/paths.md` in the setup skill). This also applies
when the project has no JTBD corpus. Give each run its own directory so a
re-walk preserves the baseline.

For example, with `walk_dir` set to the absolute directory for this run:

```bash
mkdir -p "$walk_dir"
agent-browser --session "$walk_session" screenshot "$walk_dir/step-03-mobile.png"
agent-browser --session "$walk_session" errors --json
agent-browser --session "$walk_session" console --json
```

Name the evidence directory once and cite individual filenames in the walk
and findings. For each step record new page exceptions and relevant console
messages, or that neither appeared. The two commands inspect separate logs.
When using another browser tool, record which logs it exposes. An unavailable
log is a verification gap. If a message coincides with a failed action,
describe what the actor saw.

## The mode gate

A claimed mode is only as strong as the evidence behind it. Before writing
"Driven" in the basis, check the row:

| Claim | Requires | Not sufficient |
| --- | --- | --- |
| Driven | A step-NN screenshot for every step, at every tier claimed, plus page-error and console checks | "I navigated through it"; screenshots of only the breaks; a desktop-only walk presented as covering mobile |
| Prototype | An ordered artifact for every transition claimed | A verbal description of the prototype |
| Static | The screenshots themselves | Someone else's description of them |
| Code | The files read, cited `file:line` | — (weakest already) |

Missing evidence does not block the walk — it **downgrades the claim**. A walk
with gaps in its screenshot trail reports the mode the evidence supports, and
lists the undocumented steps as **Not verified**. Never let the intended mode
outrun the captured evidence.

## Mobile checks folded into the walk

While on the mobile tier, these ride along at each step — they are owned
elsewhere and route there as findings:

- **Tap targets** (`layout-rules` rules 23–24): measure the actual element via
  the annotated screenshot or the DOM, don't eyeball. 24×24 CSS px minimum,
  44×44 for primary actions.
- **Horizontal scroll**: the page body must not scroll sideways at the mobile
  tier (`layout-rules`).
- **Hover-only affordances**: anything reachable only by hover is invisible on
  this tier — a Q2 break, and a `layout-rules` rule 23 finding.
- **Both themes** (`layout-rules` rule 29): when the product ships two, the
  screenshot trail covers the walked path in both at least once per tier.
  Contrast stays measured, never eyeballed — `design-tokens tokens contrast`.
