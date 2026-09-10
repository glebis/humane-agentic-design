# Sound Studio design sources

This is a prototype-specific source map, not a second canonical token system.

The visual authority is the current website at `/Users/glebkalinin/Sites/humane-agentic-design-site/`: `tokens.css` supplies color, typography and spacing; `index.html` supplies actual layout and control conventions. A local `site-tokens.css` snapshot is used for a self-contained prototype. Update that snapshot from the website when its design changes.

Use black `#090909`, paper `#F3F0E8`, red `#D01920` and silver `#B8B5AC`; Archivo for display/body and IBM Plex Mono for labels. Font availability and fallback are documented in the README. The instrument should use restrained rules, square control edges and clear grouping, with a legible waveform and responsive controls.

The main repository's `DESIGN.md` and `design.tokens.json` were inspected. Their amber/Berkeley Mono direction differs from the actual website and is not the styling authority for this iteration. Neither canonical source is changed here.

Product scope and behavior live in `README.md`; sound-design evidence and original application choices live in `RESEARCH.md`. The preserved earlier implementation and exports are in `comparison-v1/`.
