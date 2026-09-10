# Luna implementation summary

This pass finished the existing Tone.js 15.1.22 prototype in place. It keeps
the original six role cues and the dub, FM and layered studies, with the
existing offline renderer and WAV/export semantics.

- `app.js?v=studio-4` now resumes audio directly from Play or Space, keeps
  Stop/Mute, suppresses Space defaults and repeats, and stops on Escape, blur,
  and visibility changes. Hover preview remains gated behind an explicit Play
  or Space gesture.
- Local storage key `humane-sound-studio-v3` stores schema 3 drafts by preset
  id, selected preset, loop settings and keyboard preference. Imported presets
  are listed and restored on reload. v1 events migrate missing duration to the
  current config duration and missing velocity to `0.65`.
- New control ids: `loop-toggle`, `loop-seconds`, `keyboard-toggle`,
  `note-grid`, `selected-note`, plus row inputs for note duration and velocity.
  The grid edits relative pitch intervals across the bounded eight-step event
  sequence; exact timing, duration and velocity remain available in the row
  editor.
- `Auditioner.play()` accepts bounded looping and playback-rate options for
  the relative computer keyboard (A S D F G H J K). It uses the rendered
  buffer, so no new DSP path or remote request is introduced.
- `comparison-v1/` now resolves Tone.js, fflate and wav-encoder through the
  shared `../vendor/` directory and preserves its original implementation and
  audio.

No runtime verification is claimed here; the parent pass owns browser checks
and generated verification outputs.
