# English microtypography

Use this reference only for spans established as English. A house style wins.

## Safe protected pairs

Use a nonbreaking space (`U+00A0`) where a break would separate a unit that is
read as one:

- initials and surname: `J.\u00A0R.\u00A0R.\u00A0Tolkien`;
- title and name when the title is abbreviated: `Dr\u00A0Ahmed`;
- number and spaced unit: `24\u00A0km`, `18\u00A0°C`, `320\u00A0px`;
- section/paragraph sign and number when the sign precedes it: `§\u00A03`;
- a short date or time component only when the medium's wrapping policy calls
  for the whole expression to stay together.

Do not insert a space where the selected convention has none: `$50`, `75%`,
and `10:30` normally remain closed. Do not protect every preposition or every
`a`/`I` by default. Preventing English widows that aggressively is a layout or
house-style choice, not a universal language rule.

## Standard-dependent choices

Ask or read the house style before changing:

- US vs British spelling;
- double vs single outer quotation marks;
- punctuation inside or outside closing quotation marks;
- serial comma;
- spaced en dash, closed em dash, or another interruption style;
- date order and abbreviations.

Apostrophes inside ordinary prose may be curled mechanically when the token is
clearly a contraction or possessive. Leave primes, feet/inches, code, and
identifiers alone.

## High-confidence mechanics

- Remove a space before `, . : ; ? !` and keep the required following space,
  except in code, URLs, decimals, abbreviations, and locale-formatted numbers.
- Use a real ellipsis only if the selected standard calls for it; never convert
  three dots inside code or a deliberate loading/status animation.
- Use `×` for dimensions or multiplication in prose when `x` is not part of a
  model name or identifier.
- Do not replace a hyphen in a compound merely because an en dash looks more
  polished. Meaning decides the mark.
