# Humane Sound Studio

A local sound workbench and reusable preset renderer. Six quiet interface cues, plus one longer dub-delay study. No account, API key, model, or network service is needed. The website and canonical sound-effects skill are unchanged.

## Audition

From this directory, run `python3 -m http.server 8766 --bind 127.0.0.1`, then open http://127.0.0.1:8766/ in Chrome. All browser dependencies are already vendored; npm install is unnecessary for auditioning.

Select a preset and choose **Play sound**; the first Play or Space gesture resumes the browser audio context directly. Changing controls never plays automatically. Space anywhere except native form controls — checkboxes, selects and buttons keep their own Space activation — explicitly resumes audio and plays the current rendered sound, text fields and sliders included. Holding Space does not repeat; scrolling is suppressed. The dedicated hover/focus surface previews only after an explicit Play or Space gesture, with a 350 ms rate limit. **Mute** suspends audio; **Stop**, Escape, window blur and visibility changes stop the current cue. Audio never auto-resumes on reload.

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

Each WAV is PCM16 stereo at 44.1 kHz. Defaults peak around −27 to −30 dBFS. Rendering only attenuates peaks above −12 dBFS; it never normalises quiet cues upward. Perceived loudness still depends on the user's playback level. The waveform display scales visually to show the shape; its labelled peak reports the actual signal.

## Reuse

Load `vendor/Tone.js` before importing `engine.js`. The engine exports `PRESETS`, `validateConfig`, `validateEvents`, `renderSound(config, events)`, `toWav(rendered)`, `receiptFor(rendered, name)`, and `Auditioner`. `humane-tone/1` JSON contains a flat config plus up to eight timed notes. UI and renderer are separate modules.

Tone.js 15.1.22 supplies Synth, Filter, FeedbackDelay/PingPongDelay, JCReverb, Volume and OfflineContext. Application code supplies configuration, routing, consent, tail trimming and receipts. Dub mode is a filtered ping-pong interpretation; it does not emulate tape hardware. JCReverb uses a fixed Schroeder network, avoiding randomly regenerated convolution impulses. Each preview is rendered offline, then the exact same buffer is played or encoded.

WAV encoding uses wav-encoder 1.3.0; ZIP export uses fflate 0.8.2. All three dependencies declare MIT licensing; notices and upstream metadata are in `vendor/`. The WAV encoder is archived upstream. `package-lock.json` pins dependencies, and `npm run vendor` rebuilds local browser copies after `npm ci --ignore-scripts`.

## Verification and next integration

The preserved v1 report `verification/report.json` records the earlier Chrome 152 checks: seven non-silent valid WAVs, identical repeated render hashes, all 16 controls affecting exports, preview/export equality, preset import, enable/play/stop/mute behavior, zero external requests, no page errors and no horizontal overflow at 390 px. Desktop/mobile screenshots were inspected. These are technical checks, not a human listening review. Safari/iOS and Firefox are not verified; JCReverb requires AudioWorklet support in a secure context (localhost qualifies). Cross-browser byte-identical output is not promised.

With a local server running and Playwright plus installed Chrome available, run `npm test`. On the authoring machine, Playwright was resolved through `NODE_PATH=/opt/homebrew/lib/node_modules`. The test runs headless and writes the sample family; it does not download browsers.

Next: audition and choose cues, then integrate selected WAVs with explicit sound consent, persistent mute, keyboard equivalents and restrained event rate limits. Hover is available for experimentation, not a recommendation to make every navigation item sound. The site can consume WAVs without shipping Tone.js. A later skill adapter needs provider-specific duration validation, format handling and a receipt namespace; see `RESEARCH.md` for alternatives and the inspected interface mismatches. `comparison-v1/` remains a runnable snapshot using the shared `../vendor/` libraries and its original audio.

## Current studio verification

`verification/audio-v2.json` records nine non-silent PCM16 stereo 44.1 kHz exports, effective FM/chord/layer/velocity controls, v1 import compatibility and no mobile page overflow at 390 px. Independent renders have the same frame count and differ by less than 1e-6 full-scale sample amplitude in this Chrome run; tiny floating-point changes can change PCM hashes. The current preview and exported WAV use the exact same buffer. `verification/interactions-v2.json` covers persisted edits and imports, no autoplay after reload, global Space, keyboard release, typing exclusion, grid editing, isolated reset and mute. Browser checks are technical evidence, not a listening-quality judgment.

The local token snapshot names Archivo and IBM Plex Mono. Font binaries are not bundled: the browser uses those fonts if locally available, otherwise the declared sans-serif/monospace fallbacks. No font service or other external request is needed at runtime.
