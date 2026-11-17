"""The single import point for typography conformance truth.

`humane/skills/typography/scripts/typography.py` is the helper the typography
skill ships. This module is the only place in `evals/` allowed to import it.

HONEST SCOPE. Reusing the shipped helper makes this a CONFORMANCE oracle for
sub-fixture B: it can confirm that a planted span really is detected by the
rules the skill ships, and that clean or bait text is not. It cannot say
whether those rules are the right ones, and it says nothing at all about the
two construction-only classes (straight quotes, double spaces) that the skill
text claims but the helper does not implement. Those classes are true by
construction alone, and the manifest records which tier each defect is in.

Dev-only. Nothing under `humane/` imports this.
"""

import sys
from pathlib import Path

_SCRIPTS = (Path(__file__).resolve().parents[2]
            / "humane" / "skills" / "typography" / "scripts")
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

import typography as _t  # noqa: E402

NBSP = _t.NBSP
STANDARD = {"en": "chicago", "ru": "lopatin"}

__all__ = ["NBSP", "STANDARD", "mechanical", "editorial", "format_text"]


def mechanical(text, lang):
    """[(rule, matched_text, line)] the shipped helper reports for `text`."""
    return [(f.rule, f.text, f.line) for f in _t.mechanical_findings(text, lang)]


def editorial(text, lang):
    return [(f.rule, f.text, f.line)
            for f in _t.editorial_findings(text, lang, STANDARD[lang])]


def format_text(text, lang):
    """The helper's own mechanical formatting, used as a reference arm."""
    return _t.format_mechanical(text, lang)[0]
