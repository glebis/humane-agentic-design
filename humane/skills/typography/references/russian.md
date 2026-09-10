# Russian microtypography

Use this reference only for spans established as Russian. A publisher's house
style wins over these baseline rules.

## Safe protected pairs

Use a nonbreaking space (`U+00A0`) for units that should not split:

- one-letter prepositions and conjunctions with the following word:
  `в\u00A0городе`, `к\u00A0дому`, `с\u00A0утра`, `у\u00A0нас`, `о\u00A0книге`,
  `а\u00A0также`, `и\u00A0снова`;
- initials and surname: `А.\u00A0С.\u00A0Пушкин`;
- number and unit or abbreviation: `24\u00A0км`, `18\u00A0°C`, `2026\u00A0г.`;
- signs and their number: `№\u00A05`, `§\u00A03`;
- the word before a sentence dash: `решение\u00A0— это`, so the dash does not
  begin a line by itself.

Protection of two-letter prepositions and conjunctions (`на`, `по`, `из`,
`за`, `не`, and others), whole dates, and multiword abbreviations varies by
standard and medium. Ask before applying it broadly.

## Standard-dependent choices

Ask or read the house style before changing:

- mandatory vs selective `ё`;
- outer `«ёлочки»` and inner quotation-mark policy;
- em dash vs another dash character and the exact surrounding spaces;
- initials before or after the surname;
- abbreviations, date forms, and digit grouping;
- whether short function words are protected minimally or aggressively.

The common baseline for a sentence dash is a nonbreaking space before the em
dash and an ordinary space after it. Direct speech and numeric ranges are
different constructions; do not apply the sentence pattern to them blindly.

## High-confidence mechanics

- Remove spaces before `, . : ; ? !` while respecting decimals, initials,
  abbreviations, URLs, and code.
- Keep `№` and `§` before their number, separated with a nonbreaking space.
- Use `×` in prose dimensions or multiplication when `x` is not an identifier
  or model name.
- Treat `е`/`ё` as spelling, not typography. Never bulk-convert it without the
  selected policy and a dictionary or approved word list.
