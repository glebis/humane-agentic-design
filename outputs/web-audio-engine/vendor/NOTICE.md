# Dependency notices

This prototype vendors browser-ready code, so opening the workbench makes no CDN or API requests.

- **Tone.js 15.1.22** — MIT, Yotam Mann. See `Tone.LICENSE.md` and the bundled `Tone.js.LICENSE.txt`. Source: https://github.com/Tonejs/Tone.js
- **fflate 0.8.2** — MIT, Arjun Barrett. See `fflate.LICENSE`. Source: https://github.com/101arrowz/fflate
- **wav-encoder 1.3.0** — MIT, author Nao Yonamine (mohayonao), as declared in the included upstream package metadata and README. Source: https://github.com/mohayonao/wav-encoder . Upstream is archived and does not ship a separate LICENSE file. The original implementation is unchanged inside a small CommonJS-to-ES-module wrapper; it only encodes locally generated PCM data.

Exact versions and npm integrity values are recorded in the prototype's package-lock.json. Run `npm run vendor` after an intentional dependency change; do not silently swap library versions. These libraries create the sound and its effects; application code handles presets, routing, consent, audio-buffer trimming, receipts, and controls.
