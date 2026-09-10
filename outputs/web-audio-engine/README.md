# Humane Sound Studio

A local sound workbench and reusable preset renderer. Six quiet interface cues plus three labelled studies. No account, API key, model, or network service is needed.

## Audition

From this directory, run `python3 -m http.server 8766 --bind 127.0.0.1`, then open http://127.0.0.1:8766/ in Chrome. All browser dependencies are vendored; `npm install` is unnecessary for auditioning.

Select a preset and choose **Play sound**; the first Play or Space gesture resumes the browser audio context directly. Changing controls never plays automatically. Playback continues while you tweak controls — the preview re-renders and keeps playing as each change settles. **Play sound** doubles as **Stop** while playing; Escape, window blur and visibility changes also stop the current cue. Space anywhere except native form controls — checkboxes, selects and buttons keep their own Space activation — explicitly resumes audio and plays the current rendered sound, text fields and sliders included. Holding Space does not repeat; scrolling is suppressed. The dedicated hover/focus preview surface plays only after an explicit Play or Space gesture, with a 350 ms rate limit. Audio never auto-resumes on reload.

Edits are stored locally under `humane-sound-studio-v3` (schema 3), including the selected preset, loop and computer-keyboard preferences, factory drafts, and imported presets. The selected preset and the loop/keyboard preferences are mirrored in the URL (`?preset=…&loop=1&keys=1`); reloads and shared links restore them. v1 event files remain valid: missing duration falls back to the current duration and missing velocity falls back to `0.65`. The pitch grid is a compact relative interval editor for up to eight notes; the row editor remains canonical for exact time, duration and velocity values. Loop length is in seconds and cannot be shorter than the rendered cue including its tail; longer periods add a silent gap. Computer keyboard notes use A S D F G H J K as relative pitches and are disabled while typing in text controls.

**Export WAV** downloads the current rendered preview. **Export preset** saves settings, notes, and a SHA-256 render receipt for import. **Export preset family** exports the factory presets rather than the current edits. The ready-made files and ZIP are in `samples/`.

| File | Role | Duration including tail |
| --- | --- | --- |
| hover.wav | Rounded hover bleep | 0.412 s |
| focus.wav | Keyboard focus / selection | 0.416 s |
| press.wav | Committed action | 0.324 s |
| settle.wav | Panel catch | 0.439 s |
| complete.wav | Two-note completion | 0.540 s |
| boundary.wav | Muted boundary pulse | 0.418 s |
| dub-study.wav | Longer filtered stereo echo study | 2.884 s |
| fm-study.wav | FM triad study | 1.543 s |
| layer-study.wav | Layered fifth study | 1.035 s |

Each WAV is PCM16 stereo at 44.1 kHz. Defaults peak around −27 to −30 dBFS. Rendering only attenuates peaks above −12 dBFS; it never normalises quiet cues upward. Perceived loudness still depends on the user's playback level. The waveform display scales visually to show the shape; its labelled peak reports the actual signal. A small envelope sketch in the Shape group previews the final attack–hold–release shape.

## Reuse

Load `vendor/Tone.js` before importing `engine.js`. The engine's export block carries the full surface: `PRESETS`, `ENGINE`, `MAX_EVENTS`, `SAMPLE_RATE`, the `LIMITS` / `EVENT_LIMITS` / `VOICE_MODES` / `CHORDS` constants, `validateConfig`, `validateEvents`, `renderSound(config, events)`, `toWav(rendered)`, `receiptFor(rendered, name)` and `Auditioner`. `humane-tone/2` JSON contains a flat config plus up to eight timed notes; `humane-tone/1` presets and imports stay valid. UI and renderer are separate modules.

Tone.js 15.1.22 supplies Synth, FMSynth, Filter, FeedbackDelay/PingPongDelay, JCReverb, Gain, Volume and OfflineContext. Application code supplies configuration, routing, consent, tail trimming and receipts. Dub mode is a filtered ping-pong interpretation, not tape emulation; JCReverb uses a fixed Schroeder network. Each preview is rendered offline, then the exact same buffer is played or encoded.

WAV encoding uses wav-encoder 1.3.0; ZIP export uses fflate 0.8.2. All three dependencies declare MIT licensing; notices and upstream metadata are in `vendor/`. The WAV encoder is archived upstream. `package-lock.json` pins dependencies, and `npm run vendor` rebuilds local browser copies after `npm ci --ignore-scripts`.

## Verified

`verification/` holds the receipts: `report.json` (v1, Chrome 152), `audio-v2.json` (nine non-silent 44.1 kHz exports, effective FM/chord/layer/velocity controls, v1 import compatibility) and `interactions-v2.json` (persisted edits and imports, no autoplay after reload, global Space, keyboard release, typing exclusion, grid editing, isolated reset, Play/Stop toggle). Independent renders match in frame count and differ by less than 1e-6 full-scale amplitude; tiny floating-point changes can change PCM hashes. The current preview and exported WAV use the exact same buffer. Browser checks are technical evidence, not a listening-quality judgment; Safari/iOS and Firefox are not verified, and cross-browser byte-identical output is not promised. Re-run with `npm test` (headless Chrome via Playwright, resolved through `NODE_PATH=/opt/homebrew/lib/node_modules` on the authoring machine); it writes the sample family and does not download browsers.

## Integrating

Ship selected WAVs with explicit sound consent, persistent mute, keyboard equivalents and restrained rate limits; hover is an experiment, not a pattern to copy. The site can consume WAVs without shipping Tone.js. Skill-adapter requirements and alternatives: `RESEARCH.md`. `comparison-v1/` remains a runnable snapshot using the shared `../vendor/` libraries and its original audio.

The local token snapshot names Archivo and IBM Plex Mono. Font binaries are not bundled: the browser uses those fonts if locally available, otherwise the declared sans-serif/monospace fallbacks. No font service or other external request is needed at runtime.