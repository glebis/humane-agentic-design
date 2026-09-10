# Visual observations

Source renders: `desktop-v2.png` and `mobile-v2.png` in this directory. These are visual observations from the captured frames only; they do not establish interaction behaviour.

## Desktop

- The page is presented as a dark, single-column studio with a left signal-family rail and a larger editor panel to its right. The main hierarchy is visible in one frame: page title and introduction, selected sound, waveform/playback, parameter groups, note sequence, pitch grid, and export controls.
- The selected `Hover` row is marked with a red vertical accent and a darker row background. The active `PLAY SOUND` control is red; `STOP`, `AUDIO OFF`, and the disabled-looking `TRY HOVER / FOCUS` control are visually distinct.
- The waveform, labels, values, sliders, note-sequence fields, pitch-grid cells, and bottom export controls are all visible within the captured viewport. No obvious clipping is visible in the desktop frame.
- The lower editor is dense: three parameter columns are followed by a full-width note sequence and pitch grid. Fine-print labels and small numeric values remain legible at the captured resolution but are visually subordinate to the waveform and primary controls.
- The footer line and links sit below the main bordered editor; the frame includes the full editor and footer without visible overlap.

## Mobile

- The layout becomes a narrow single column. The left signal-family navigation is moved above the sound editor into a horizontally clipped row: `Hover` and `Focus` are visible, while the next `Press` item is cut off at the right edge. The frame provides visual evidence of a horizontal overflow region, but not of its interaction behaviour.
- The mobile header shows the `Humane` mark at left with clear space around it; the desktop instrument tagline is not visible in this narrow capture, so the earlier header overlap is no longer present.
- The introductory paragraph wraps into many short lines and remains inside the page width. The page title and intro are visible without vertical overlap.
- In the sound editor, the `DESCRIPTION` value is a single line that runs past the visible right edge and is visibly truncated (`A small, rounded fifth-cell bleep for a ne...`).
- The waveform scales down to the narrow content width and remains visible. Playback controls are kept in one row (`PLAY SOUND`, `STOP`, `AUDIO OFF`), followed by a full-width `TRY HOVER / FOCUS` row.
- Parameter groups stack vertically in the order `VOICE`, `SYNTHESIS`, `SHAPE`, `FILTER`, `ECHO`, and `SPACE`. Each group’s sliders and values are visible; the stacked sections produce a long scroll surface.
- The note-sequence table remains wide relative to the viewport: its second row reaches the right boundary and the `×` controls sit at the edge. The pitch grid also spans most of the available width but remains visible.
- The export controls are stacked near the bottom, with `EXPORT WAV` occupying a full-width row below the two preset buttons. The footer text is visible beneath them and wraps into multiple lines.
