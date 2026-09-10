# Humane Sound Studio — Nielsen Heuristic Review

**Method / scope:** Single evaluator, text-only. Evidence limited to authorized visual observations of `desktop-v2.png` and `mobile-v2.png` plus one interaction run (`interactions-v2.json`, 2026-09-10). Severity scale: 0 = none … 4 = critical. No interactions assumed beyond supplied notes.

## Inventory
- Header: Humane mark; studio tagline (desktop)
- Title + intro paragraph
- Signal-family rail: Hover, Focus, Press… (desktop sidebar; mobile horizontal, scrollable rail)
- Selected-sound row with red accent; DESCRIPTION value
- Waveform; PLAY SOUND / STOP / AUDIO OFF; TRY HOVER / FOCUS (disabled-looking)
- Parameter groups: VOICE, SYNTHESIS, SHAPE, FILTER, ECHO, SPACE (sliders + values)
- Note sequence (row fields, × controls); pitch grid
- Export: two preset buttons + EXPORT WAV; footer + links

## Heuristics (checks / NA, or findings: severity + region)

1. **System status** — Checks: selection accent; distinct PLAY/STOP/AUDIO OFF states; visible waveform.
   - (2) Disabled-looking TRY HOVER / FOCUS shows no visible reason — desktop playback-controls region.
   - (2) Mobile DESCRIPTION truncates mid-sentence: "…fifth-cell bleep for a ne…" — mobile editor header.
2. **Real-world match** — Check: conventional audio vocabulary (waveform, FILTER, ECHO, EXPORT WAV). NA beyond labels.
3. **Control & freedom** — Checks: STOP/AUDIO OFF (mute ✓), isolated reset ✓, import restore ✓; note-row × controls present.
   - (1) No undo/confirmation visible near note-row × in either frame.
4. **Consistency & standards** — Check: same group order VOICE→SPACE and slider+value pattern on both breakpoints; standard playback/export controls.
5. **Error prevention** — Checks: isolated reset ✓; preview matches WAV export ✓; no autoplay on reload ✓.
   - (2) Mobile note-row × sits at right viewport edge — accidental-tap risk — mobile note-sequence region.
6. **Recognition over recall** — Check: full hierarchy visible in one desktop frame; mobile groups keep inline values.
   - (1) Six stacked mobile parameter groups form a long scroll surface — mobile editor region.
7. **Flexibility & efficiency** — Checks: global Space incl. text fields (explicitly requested; `spaceInTextField` ✓); keyboard release ✓; presets; direct grid editing ✓.
8. **Minimalist & aesthetic** — Check: consistent dark studio; no desktop clipping.
   - (1) Lower editor dense; fine-print labels/numerics subordinate — desktop lower-editor region.
9. **Error recognition/recovery** — NA: no failure paths exercised (`pageErrors: []`; no negative tests supplied).
10. **Help & documentation** — Check: intro paragraph + footer links visible on both breakpoints.
    - (1) No further in-frame help evident — footer/help region.

No finding reaches severity 3.

## Considered & rejected candidates
- Mobile rail cut-off (`Press`) — rejected: horizontally scrollable per local CSS; not an access finding.
- Space-vs-typing conflict — rejected: behavior explicitly requested; verified true.
- Crediting active-grid playback / keyup-cancellation fixes — rejected: exist locally, not driven in supplied tests.
- Header/tagline overlap — rejected: absent in mobile-v2.
- External-network privacy — passed (`externalRequests: []`); not a finding.

## Prioritized fixes
1. **P1 (sev 2)** Mobile DESCRIPTION: allow wrap or tap-to-expand.
2. **P1 (sev 2)** Inset mobile note-row × from viewport edge; enlarge touch target.
3. **P2 (sev 2)** Explain TRY HOVER / FOCUS disabled state (tooltip/helper line).
4. **P2 (sev 1)** Add or verify undo/confirm for destructive note/grid edits.
5. **P3 (sev 1)** Reduce desktop lower-editor density (spacing, larger fine print).

## Checked / not checked
**Checked:** persistence; no autoplay on reload; Space in text fields; keyboard release; grid edit; preview-WAV exactness; import restore; isolated reset; mute; zero page errors; zero external requests.
**Not checked:** keyboard-typing paths (explicitly excluded); new grid-playback & keyup-cancellation fixes; mobile rail scroll interaction (CSS-inspected only); hover/focus preview behavior (control disabled-looking in frames); touch-target metrics; assistive technology; failure/error paths; live interaction (frames are static).

## Verdict (scoped)
**Conditional pass.** Every exercised functional check passes; both frames show a clean, unclipped hierarchy; all findings are severity ≤2 and concentrate in mobile information display and edge affordances. Limitations: single-evaluator heuristic review of two static frames plus one automated run — no user testing, no second rater for score reliability, no source review by this evaluator. Conclusions hold only within the supplied evidence.

## Local handoff qualification

Pi/GLM produced the review above from Luna screenshot descriptions and the approved test notes; it did not view images or receive source/skill files. The local coordinator applied the Humane Nielsen skill structure, but the generated review exceeded its five-finding cap and used a nonstandard verdict. Preserve it as a limited review, not a clean approval. Scoped verdict: **Minor issues only / Needs changes** for the evidenced mobile description clipping and edge-bound note controls. Long scrolling or density alone is not an established defect; absent in-frame undo/help is not proof those capabilities are missing. The hover control already has an explanatory title attribute in source.

The final interaction report subsequently passed keyboard typing exclusion, delayed-keyup cancellation, loop silent gap/restart, loop Stop, and clearing the stopped grid indicator. The review's claim that keyboard typing was excluded from testing is incorrect: `keyboardTypingExcluded` tests that playback is suppressed while typing. Active note timing is source-checked against AudioContext time, but no timed visual assertion was run. No Safari/iOS, Firefox, touch-device, assistive-technology, or listening-quality validation is claimed.
