# Editorial and artifact pass

This pass prevents a mechanical cleanup from becoming an unrequested rewrite.

## Classification test

Before changing a span, ask:

1. Is there exactly one correct form under the declared language and standard?
2. Can the change alter meaning, emphasis, rhythm, tone, or the author's
   identity?
3. Is the span protected code, a URL, an identifier, a placeholder, a title,
   a brand spelling, or a verbatim quotation?

Only a “yes, no, no” answer is mechanical. Otherwise report an editorial choice
or leave the protected span untouched.

## Common agent-output artifacts

Detect the observable mark, not an alleged origin.

| Pattern | Mechanical treatment | Editorial treatment |
| --- | --- | --- |
| `U+FFFD`, stray zero-width characters, literal `\\u00A0` in reader-facing prose | Fix when the intended character is certain; otherwise flag corruption | — |
| Doubled spaces or a space before terminal punctuation | Fix outside protected spans | — |
| Unmatched `*`, `**`, `_`, backtick, or bracket | Fix only when the intended delimiter is unambiguous | Ask whether it is literal or damaged markup |
| Mixed hyphen/en dash/em dash for the same construction | Normalize only after the construction and standard are established | Ask when the marks signal different relationships |
| Repeated em dashes, arrows, bullets, emoji, ornamental symbols | Remove only exact accidental duplicates | Report density and reading effect; do not call it “AI style” |
| Fake or unresolved citation markers such as `[source]`, `[citation needed]` | Flag; never invent or delete evidence | Ask for the source or authorization to remove the claim |
| Template residue such as `{name}`, `TODO`, `TBD`, or `<insert…>` | Flag; preserve by default | Ask for the missing value |

Do not treat `—`, `→`, `•`, `✓`, emoji, headings, or parallel syntax as errors
merely because language models often emit them. Context decides whether they
are content, UI notation, or residue.

## Spelling pass

Separate three confidence levels:

- **Certain mechanical typo:** transposed or duplicated character where the
  intended word is uniquely clear in context. It may be corrected and logged.
- **Standard-dependent spelling:** US/UK variants, `ё`, capitalization, hyphen
  vs closed compound, abbreviation. Ask or cite the house rule.
- **Authorial or domain term:** proper name, product term, neologism, quoted
  speech. Preserve it and query the author; a generic dictionary is not proof.

Never claim dictionary coverage unless a named dictionary, spellchecker, or
project word list was actually used. A manual pass is exactly that.

## Report shape

Keep corrections and decisions visibly separate:

### Mechanical corrections

| Location | Before | After | Rule |
| --- | --- | --- | --- |
| paragraph 2 | `24 km` | `24 km` | Number and unit are a protected pair |

### Editorial choices

| Location | Current | Options | Decision needed |
| --- | --- | --- | --- |
| heading 3 | `Color` | `Color` / `Colour` | Confirm US or British house style |

Do not mix a proposed rewrite into the mechanical table. If an authorial choice
blocks several downstream punctuation decisions, ask once and group them.
