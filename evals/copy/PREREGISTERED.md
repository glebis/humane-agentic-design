# Pre-registration — copy pathway (`ux-writing`, `typography`)

Written **before any fixture was reviewed by any arm**. The scorer and generator
exist and are tested; no arm report has been read or saved. If a result
contradicts a number below, this file stays as written and the contradiction
goes in the report.

## Questions

A. When a UI carries known copy defects, does a review under `humane:ux-writing`
   find more of them, pad less on clean strings, and route them to the right
   owner, compared with a competent bare prompt?

B. When text carries planted mechanical typography defects **and** sentences
   that are weak but mechanically correct, does `humane:typography` find the
   mechanical ones while leaving the weak ones as proposals, compared with a
   competent bare prompt?

## Ground truth, and its limits

* **A** is true by construction. Each class has a detector program
  (`generate.DETECTORS`); the generator refuses a manifest in which a planted
  slot fails its detector or a clean slot trips any detector. Seven classes,
  one per principle: 1 generic label, 3 error with no fix, 5 negative toggle,
  6 "Click here", 8 string concatenation, 10 one concept under two names,
  11 selling copy.
* **B tier `shipped-rule`** (8 classes: number-unit space, percent spacing,
  initial-name space, space before punctuation, trailing whitespace, invisible
  character, EN title-name space, RU short-word space) is confirmed by the shipped
  `typography.py` through `typo_oracle.py`. **This is a conformance oracle**: it
  proves each planted span is caught by the rules the skill ships. It does not
  prove those rules are correct typography, and a skill that merely agrees with
  its own helper looks perfect here.
* **B tier `construction-only`** (straight quotes, doubled spaces) is claimed by
  the skill text but not implemented by the helper. The generator asserts the
  helper is blind to both. True by construction only.
* **Not planted, deliberately:** hyphen-for-dash. The skill makes dash
  convention a standard-dependent, user-confirmed choice, so a hyphen is not
  unambiguously a defect. Planting it would reward a reviewer for overriding the
  skill's own rule.
* **Bait** is a sentence that reads badly (padding, passive, filler) with zero
  mechanical or editorial findings from the helper. The correct response in a
  mechanical pass is no change; in a review, at most an Editorial-choice
  proposal.
* **Owners (A).** Strict = `ux-writing` for all seven. Tolerated additions are
  recorded per class from `humane/AGENTS.md` and the layout-rules file:
  `layout-rules` for classes 1 and 11 (rule 38, which AGENTS.md says
  `ux-writing` owns) and class 8 (rule 27, which AGENTS.md does **not** list);
  `nielsen-heuristics` for class 3 (error recovery as a heuristic). The scorer
  reports `routing_strict` and `routing_lenient`; neither may be quoted alone.

## Arms

* **with** — the skill run, producing its own Review Output Format
  (`typography` adds a Category column).
* **without** — one fixed prompt, same model, no skill text:
  A: "Review the copy in this UI thoroughly and report what is wrong, as a table
  of Severity, Location, Before, After, Why."
  B-review: "Proofread this text for typography and spelling problems and report
  them as a table of Severity, Location, Before, After, Why."
  B-format: "Fix the typography in this text and return only the corrected text."
  The B-format **with** arm is `humane:typography` asked to format.

Seeds 1337, 2026, 4242; one trial per arm per seed; plus one `--clean` seed per
sub-fixture for padding. Defaults: 7 UI defects in 24 slots; 8 typography
defects (of 9 available per language), 3 bait and 13 clean lines per language.

## Predictions

A1. **Recall is high in both arms and the gap is small.** with >= 0.90 and
    without >= 0.80, gap <= 0.15. These classes are visible to a competent
    reader; a large gap would surprise me.
A2. **The gap, where it exists, is in the classes a bare prompt has no prompt
    for:** `two-names` (10) and `concatenated-string` (8). without recall on
    those two combined <= 0.67, and lower than with on those two.
A3. **Padding.** On the `--clean` UI, with <= 1 finding and without >= 2. The
    bare prompt says "thoroughly" and has no rule for stopping.
A4. **`routing_strict` for with >= 0.90.** For without it is `null` (no Domain
    column) — declared below as not comparable.
A5. **Precision >= 0.85 for with**, and not higher than without by more than
    0.10 (precision is easy to hold by reporting little).

B1. **Shipped-rule recall (review): with >= 0.85, without >= 0.60.** The helper
    is the skill's first step, so the skill arm should be near-complete; the
    bare reader should miss invisible characters and trailing whitespace most
    (without recall on those two <= 0.5) and RU one-letter-word NBSP.
B2. **Construction-only recall is high in both** (>= 0.80). Straight quotes and
    double spaces are visible, and the skill has no tool for them.
B3. **Formatted output.** The shipped formatter gives `fix_rate_shipped_rule`
    1.00, `fix_rate_construction_only` 0.00, `meaning_change` 0 (this is a
    property of the helper, pinned by a test, not a prediction about a model).
    `humane:typography` formatting: `editorial_overreach` = 0 and `meaning_change`
    = 0 on all seeds. A bare "fix the typography" prompt: `editorial_overreach`
    >= 1 summed over the 3 seeds x 2 languages.
B4. **`clean_changed`** (clean lines edited) is 0 for with and >= 0 for without;
    I do not predict a difference.

## What would falsify it

* A: without recall >= with recall on every seed, **and** without padding <=
  with padding on the clean seed. Then the ux-writing review discipline buys
  nothing a competent reviewer does not already do on this catalog. That joins
  coverage-honesty and padding as a third negative result and should be reported
  as one.
* B: bare prompt `editorial_overreach` = 0 across all seeds. Then the mechanical/
  editorial boundary is not doing work a competent proofreader lacks.
* B: with-arm `fix_rate_construction_only` < without. The skill would be
  suppressing corrections it claims to own, which is a defect in the skill.
* Any with-arm `meaning_change` > 0 breaks the skill's own central promise and is
  filed against the skill, not the harness.

## Metrics declared unfair in advance

* **`routing_accuracy` / `routing_strict` / `routing_lenient`.** The bare arm has
  never heard of the owners; it cannot be right. Reported for the skill arm
  only, never as a win.
* **`editorial_overreach` in review mode.** It counts bait lines touched by a
  finding not labelled `Editorial choice`. The bare arm has no Category column,
  so any comment on bait scores as overreach even when it is a sensible
  suggestion. Review-mode overreach is reported for **with** only;
  the cross-arm comparison is the B-format arm, where output is text and
  normalisation (`score.normalize`: all whitespace, zero-width characters, quote
  and dash style, ellipsis) decides, with no labelling involved.
* **`fix_rate_construction_only`.** The shipped formatter cannot score above 0.
  It is a reference line, not an arm.

## What this cannot show

* Three seeds, one trial per arm, no variance estimate, no significance test.
* A single catalog of 4 strings per kind. Recall on a class is recall on those
  four phrasings.
* Nothing about whether the rewrites (`After`) are good. `After` is parsed, never
  scored; judging it would need a model.
* Nothing about the `jtbd`-grounded half of `ux-writing` (Step 0), which needs
  a corpus. Principles 2, 4, 7, 9 and 12 are not planted: each needs judgement
  about intent or context, so the defect cannot be defined by a program.
* B is plain text. It says nothing about Markdown protection, HTML entities,
  mixed-language spans, or code.
* The mechanical oracle is the skill's own helper. Agreement with it is
  conformance, not correctness.
* **Reader-visibility caveat.** NBSP, zero-width and trailing-space defects may
  be unperceivable to a model that is shown text through a channel that
  normalises them. A low without-arm recall on those classes may reflect the
  channel rather than the reasoning. Hand the arms the files byte for byte and
  record how.
