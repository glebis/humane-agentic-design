# Colour studies

Separate the artwork being recoloured from the reference supplying colours.
Keep the selected version unchanged. Use the user's latest explicit choice.
When only exploring a palette, use a small sample of the intended
content and label it as a study. Preserve states and text in interface studies.

## Make the explorer

From the skill directory, pass the artwork PNG. Write a new file in the user's working
folder. Use a fresh name for each version.

```sh
python3 scripts/colours.py /work/art.png /work/studies.html
```

Open the file locally and share the link. The HTML embeds the artwork.
No server or external service is needed. The browser detects solid
interiors and groups nearby shades. Inspect the result before varying it.
Use Change artwork to replace the target. Auto, Finer and Broader restart
detection with different grouping of textured areas. To specify exact
pigments, append any number of distinct quoted hex values to the command,
for example `'#2520ba' '#edff45'`. This overrides automatic detection.

Lock the colours the user wants to preserve before trying presets. Each
lock holds the current value across wheel drags, source imports, swaps,
thumbnails and resets. Unlock all before redetecting or restoring the
whole artwork. Save before changing artwork or detection settings.

The preview maps pixels to nearby pigments and estimates mixed edges.
Small details, photographs and gradients may need manual correction.
The same colour in two places shares one control. Inspect text and edges
and re-render the chosen palette in the editable source when available.
Keep shared tokens unchanged.

## Bring in colour

- Paste a single hex value, CSS, DESIGN.md, or brand or design token JSON.
  File selection and drop also work. Prefer resolved values. The reader
  samples opaque literals including sRGB component arrays. For aliases,
  themes, or unsupported formats, supply resolved CSS from the desired theme.
- Drop an image, paste a screenshot, or use Capture page and select a tab
  or window in the browser picker. Capture samples one frame locally.
  If unavailable, use a screenshot. For a PDF, slide, video, or physical
  object, use a page render, still, or photograph. Crop to the relevant
  area first. Record the source and page or state alongside the choice.
- Choose an unlocked colour and tap a swatch, or apply the source palette
  in lightness order. Short palettes can repeat colours. Review the
  assignment. Samples from images are approximate. A single swatch also
  seeds the variations. Derived colours may fall outside the brand palette.

## Libraries and print references

Use Palette library for CSS named colours, the 216 web-safe RGB combinations
or the eight Okabe–Ito colours. Search by name or hex. These are digital
references. Selecting a library alone does not apply its colours.
Palette from file also accepts GIMP GPL RGB lists and Adobe ASE RGB, Gray
and Lab samples. Unsupported ASE spaces such as CMYK are skipped. Browser
conversion to sRGB may clip colours. To keep a named reference, import a
labelled line such as `Studio blue: #334477` or a named swatch file.

For Pantone, use the user's authorised named samples. Do not invent a
number from a similar RGB colour. An exact RGB label only describes the
loaded swatch. Never imply certification or print equivalence. Verify
physical output with the appropriate guide and print provider.

- [CSS named colours](https://www.w3.org/TR/css-color-4/#named-colors)
- [Okabe–Ito palette](https://www.labcanvas.com/tools/palettes/okabe-ito)
- [Pantone colour references](https://support.pantone.com/en/are-printable-files-of-pantone-guides-available)

## Compare all libraries

Use Match all libraries without selecting a source first. The original
stays on the left. Each built-in library, palette imported in this tab
and swatch list stored with a saved variation gets an independent match.
Identical lists appear once. Scroll horizontally for more. Clear source
clears the active palette only. Reload to drop unsaved imports.

Match from defaults to Original. Current edit adds the edited image beside
the original and matches from its colours. Locked entries keep their
current values in every candidate. Review the colour names and any merge
warnings. Use this version loads the chosen palette and colours together.
Close leaves the draft unchanged. Save variation to retain a result.

## Match an artwork to a library

Select a built-in or imported library, lock any colours to preserve and
choose Match nearest. The preview compares the untouched original with
the proposed mapping. Switch the left selector to Current edit to match
the current palette instead. Locked colours always retain their current
values. The search uses the whole library, even when the swatch list is
filtered. Each unlocked colour uses the smallest Euclidean distance in
OKLab. Ties use the first entry. Multiple colours can pick the same swatch.
Check the warning and inspect small details when this happens.

Cancel leaves the editor unchanged. Apply matches keeps the result editable.
Previous edit restores the preceding state. Save variation keeps a named
copy. Map by lightness remains available as a separate tonal treatment.

## Compare

Opposites uses two hues 180° apart. Triangle cycles through three hues
120° apart. Larger palettes repeat the hues at different lightnesses. Warm and Cold shift the palette into temperature ranges.
Neighbours uses nearby hues. One hue varies lightness and saturation.
These are HSL studies. Drag around to rotate, inward to soften, or unlink
to move one point. Use hex fields or pickers for exact values, including
overlapping handles. Swap unlocked reverses the order of the free colours.

Use Save variation to name an immutable copy. Compare opens up to three
versions side by side, including Current edit. Click a thumbnail to toggle
it. Edit a copy restores the original artwork, detection colours, edits,
locks, wheel link, presets and reference swatches. Previous edit returns
to the immediately preceding workspace. Save variation again to keep a
branch. Choosing a version to edit does not imply approval.

Saved versions use IndexedDB in this browser profile, keyed by explorer
path. Use the same HTML file to resume. Moving it, clearing browser data
or using a private session can make saves unavailable. Only save local
artwork and swatches appropriate to retain. Save PNG for a portable
render and copy the colour values. Unsaved edits are temporary.
Original restores unlocked entries. Clear source also resets the variation strip.
Compare at intended size, report unmeasured contrast and hand selected
pairs to `design-tokens` for measurement. If the user wants another round
on the board, include the original and selected exports with their sources.
