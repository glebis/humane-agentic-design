# Storyboard sketch

A hand-drawn storyboard: numbered frames, one interaction per frame, labels
only. It is the ladder's answer to a question no single screen can hold —
*what can a person do here, move by move?* — for canvas, map, and agentic
interfaces where the interaction is a gesture across a space, not a click
between screens.

Template: `templates/storyboard.html`. Worked example:
`examples/storyboard-map-workflows.html`. Copy the template, keep its `<defs>`
and stylesheet unchanged, and draw frames.

## Where it sits on the ladder

Between rung 1 and rung 2. It answers more than ASCII (spatial gestures,
direction, before → after) and less than a click-dummy (nothing clicks). Use it
when the open question is about **a sequence of moves**, not screen structure
or navigation. It obeys the rung-2 output contract — one self-contained file,
notes block, smoke test — with the exceptions named below.

Never claims: layout, proportion, final copy, palette, or that the moves are
feasible to build.

## The look — prescribed, so every storyboard reads as a sketch

- **Paper and ink.** Background `#faf8f3`; frames `#fffdf8` with a 2px
  `#2d3f4522` border and 18px radius; ink `#2d3f45`; quiet ink `#8a9a9b`.
- **Handwriting embedded, never requested.** The self-containment rule bans
  font requests, so `scripts/storyboard.py new|embed` inlines Caveat (OFL) as a
  data URI; the fallback stack is
  `"Bradley Hand", "Segoe Print", "Ink Free", Noteworthy, "Chalkboard SE", cursive`.
  Titles 26px bold, labels 19px, quiet notes 15px.
- **Wobble comes from one filter**, applied to strokes and blobs, never to text:
  `feTurbulence baseFrequency=".03" numOctaves="2"` →
  `feDisplacementMap scale="3.2"`. Above 4 the lines look broken; below 2 the
  sketch reads as a precise diagram and invites pixel arguments.
- **Soft washes for groups.** Blobs are cubic-curve outlines filled with pastel
  washes at 45–60% opacity and a 1.5px `#2d3f4555` stroke. Dots are 6–9px
  circles with a 1.5px ink stroke.
- **One accent, with one meaning.** Coral `#d9734e` marks what the *system or an
  agent proposes* — a ghost placement, a suggested link, the step the agent is
  running. Solid ink is what the person owns or is doing: their own gestures
  (lasso, drag, cursor) stay ink. Never use the accent decoratively.
- **Line grammar.** Solid = exists or user-made. Dashed (`6 6`) = proposed or
  ghost. Marching dashes (animated `stroke-dashoffset`) = proposed *and waiting
  for a decision*. Arrow markers show direction of a move, not data flow.
- **The cursor** is a drawn symbol (`#cursor`), placed where the hand is at the
  moment the frame captures.

### Why colour is allowed here when rung 2 is grayscale

Storyboards of spatial interfaces need *group identity* — "these dots belong to
that region" — and grayscale washes become indistinguishable at the third group.
So the washes are allowed **as category placeholders only**: hues are arbitrary,
carry no brand, and are listed in the "what is fake" note. If anyone starts
discussing which green it is, the palette has leaked into a `design-tokens`
question; switch the washes to grays.

## Frame rules

- **One frame, one move.** A frame shows the moment of an interaction: the
  state before is implied, the gesture is drawn (cursor, lasso, arrow), the
  result is shown beside it with an arrow when it helps.
- **Numbered and titled.** `<figcaption><b>n</b> Verb-led title</figcaption>`,
  ≤ 6 words: "Lasso → new region", not "Region creation via lasso gesture".
  Sub-steps of one move are `3`, `3b`.
- **Labels, not prose.** In-frame text is ≤ 5 words per label, placed beside the
  thing it names. Keyboard hints in the quiet style (`Y accept · N reject`).
  A frame that needs a sentence to be understood is two frames.
- **Frame size.** `viewBox="0 0 460 290"` per frame in an auto-fill grid
  (`minmax(460px, 1fr)`); the finale may span the full row at `0 0 960 270`.
- **Draft copy is real words.** Use names from the actual domain (real resource
  names, real region names) — they make the sketch legible to its owner.
- **The last frame closes the loop**: where the result ends up (a file, a
  message, a saved view). A storyboard that ends mid-air hides the question of
  whether the loop is worth closing.
- **Motion is a hint, not content.** Only `pulse` (new / attention) and `march`
  (waiting for a decision) animate, both disabled under
  `prefers-reduced-motion`. The storyboard must read identically when still.

## SVG text traps still apply

`formats.md` owns them: a stylesheet rule beats a `fill` attribute, and SVG
text neither wraps nor clips. Handwriting fonts run wider than system sans —
estimate ~0.45 × font-size per character for Bradley Hand and leave a margin.

## Notes block and smoke test

The notes footer from `SKILL.md` is mandatory: the question, the job (or "no
corpus; structure is a guess"), and what is fake — always including "palette
is placeholder; washes are category identity only". Smoke test as for rung 2,
minus hotspots: open with no hash, confirm zero external requests, check every
label against its frame, toggle reduced motion and confirm nothing that carries
meaning disappears.
