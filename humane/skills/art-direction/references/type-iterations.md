# Typeface sourcing and controlled iterations

Use this route for publication work, Cyrillic/Latin type choices, or when the
first shortlist is generic. Preserve the actual copy, reading distance, target
formats, accessibility requirements and current version before making options.

## Find candidates beyond the default catalogue

- Search by job first: text face for sustained reading, compact caption or dense
  data label, expressive display. Begin from saved references, if available.
  Use [Fonts In Use](https://fontsinuse.com/) for deployed examples,
  [Fontstand](https://fontstand.com/) for independent foundries,
  [Velvetyne](https://velvetyne.fr/) for open-source specimens, and
  [ParaType](https://www.paratype.com/) for Cyrillic candidates. Treat catalogues
  as discovery; verify each finalist at the actual foundry/release.
- For each family, record role, designer or foundry, official specimen, source
  and license for the intended medium: desktop/print, website, app, or embedded
  document. A trial or a viewable specimen is not production or redistribution
  permission. Keep candidates without confirmed rights reference-only. Do not
  copy fonts from screenshots or from arbitrary CSS networks.
- Shortlist 3–5 distinct families. If expanding beyond Google Fonts, compare
  eligible options from at least two independent sources before choosing.
  Include the present choice as the control. Do not reward rarity by itself.

## Keep the comparison honest

Use real large heading, paragraph, densest caption, smallest chart labels and
longest number column. Test the actual scripts and punctuation: where used,
Ё/ё, Й/й, №, ₽, €, minus, narrow spaces, and the intended italic and bold.
Check missing glyphs by inspecting the available font file's character map, or
use browser developer tools to see which face actually rendered each script;
a loaded-family badge does not prove glyph coverage. Disable synthesized styles
when checking real weights and italics. Check tabular figures by comparing digit
advances in fixed-width numeric columns. Do not call a fallback a specimen.

For Google Fonts, the existing type-specimen renderer is suitable. For other
sources, make a standalone specimen using explicitly authorized files via
`@font-face` or the official licensed embed. Use named, explicit fallbacks;
label unrendered candidates and do not rank them. Keep font binaries out of
shared deliverables unless redistribution is expressly allowed.

## Run bounded rounds

1. **Typeface:** hold exact copy, column width, colors and all non-type geometry
   fixed. Compare baseline and alternatives side by side at the same output
   sizes. Optical size and weight can be normalized to an equivalent visual role;
   log any normalization rather than hiding it.
2. **Type system:** on the best two options, hold the family fixed per comparison;
   change one parameter per round: hierarchy/size, then line height/measure,
   then weight/spacing as needed. Score legibility, recognizability and fit
   separately. Report which change fixed which observed problem.
3. **Composition:** lock the strongest type system and vary margins, grid or
   image/caption placement, one at a time for diagnosis. If the brief needs a
   different concept, do that as a separate whole-composition branch.
4. **Critique:** inspect target phone/desktop widths or final print size. Record
   the measured outer margins, the tightest label gaps, overflow or collisions,
   and whether every caption clearly belongs to its figure. Verify font
   loading, glyphs, licensing and numeric alignment again in the export.
   Fix blockers and re-render; stop after a pass with no new blockers or two
   revision rounds. Leave unresolved constraints visible.

Return the contact sheet or rendered variants, one recommendation with an
observable reason, a source/license table, and the decisive before/after.
