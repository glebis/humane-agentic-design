#!/usr/bin/env python3
"""Conservative English/Russian microtypography checker and formatter.

The formatter is intentionally a filter: it reads a file (or stdin), writes
only to stdout, and has no in-place mode.  Mechanical fixes are deterministic;
editorial findings are advice and are never applied.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from dataclasses import asdict, dataclass
from typing import Iterable


NBSP = "\u00a0"
STANDARDS = {
    "en": ("chicago", "new-harts", "ap"),
    "ru": ("lopatin", "milchin", "gost"),
}

# Units whose meaning is stable after a number. Deliberately excludes bare
# English "in" and Russian "г." because both are commonly ordinary words.
UNITS = (
    "km", "m", "cm", "mm", "µm", "nm", "kg", "g", "mg", "l", "ml",
    "kW", "W", "V", "Hz", "MHz", "GHz", "MB", "GB", "TB", "°C", "°F",
    "км", "м", "см", "мм", "мкм", "нм", "кг", "мг", "л", "мл",
    "кВт", "Вт", "В", "Гц", "МГц", "ГГц", "МБ", "ГБ", "ТБ",
)
UNIT_PATTERN = "|".join(sorted(map(re.escape, UNITS), key=len, reverse=True))

# One-letter function words are the conservative common denominator. Protecting
# two- and three-letter words depends on house style and medium, so the skill
# asks before recommending that broader policy rather than this helper silently
# applying one.
RU_SHORT_WORDS = ("а", "в", "и", "к", "о", "с", "у")
RU_SHORT_PATTERN = "|".join(sorted(RU_SHORT_WORDS, key=len, reverse=True))

SPELLING = {
    "en": (
        (re.compile(r"\bteh\b", re.I), "Possible spelling error: ‘teh’; consider ‘the’."),
        (re.compile(r"\brecieve\b", re.I), "Possible spelling error: ‘recieve’; consider ‘receive’."),
        (re.compile(r"\bseperate\b", re.I), "Possible spelling error: ‘seperate’; consider ‘separate’."),
    ),
    "ru": (
        (re.compile(r"\bвообщем\b", re.I), "Possible spelling error: ‘вообщем’; consider ‘в общем’."),
        (re.compile(r"\bбудующий\b", re.I), "Possible spelling error: ‘будующий’; consider ‘будущий’."),
        (re.compile(r"\bизвените\b", re.I), "Possible spelling error: ‘извените’; consider ‘извините’."),
    ),
}

SUSPICIOUS_SYMBOLS = {
    "✨": "Decorative sparkle may be residue or intentional voice; confirm authorial intent.",
    "✅": "Decorative check mark may be residue or intentional notation; confirm authorial intent.",
    "🚀": "Decorative rocket may be residue or intentional voice; confirm authorial intent.",
    "→": "Arrow glyph may be intentional notation; confirm the symbol and accessibility intent.",
    "►": "Decorative pointer may be an LLM-style artifact; confirm authorial intent.",
}


@dataclass(frozen=True)
class Finding:
    category: str
    rule: str
    line: int
    column: int
    message: str
    text: str
    replacement: str | None = None


def _position(text: str, offset: int) -> tuple[int, int]:
    return text.count("\n", 0, offset) + 1, offset - text.rfind("\n", 0, offset)


def _finding(text: str, match: re.Match[str], category: str, rule: str,
             message: str, replacement: str | None = None) -> Finding:
    line, column = _position(text, match.start())
    return Finding(category, rule, line, column, message, match.group(0), replacement)


def _protected_ranges(text: str) -> list[tuple[int, int]]:
    """Return conservative Markdown/code-like spans that automation must skip."""
    spans: list[tuple[int, int]] = []
    offset = 0
    fence: str | None = None
    for line in text.splitlines(keepends=True):
        marker = re.match(r"^[ \t]{0,3}(```+|~~~+)", line)
        if fence or marker:
            spans.append((offset, offset + len(line)))
        if marker:
            current = marker.group(1)[0]
            if fence == current:
                fence = None
            elif fence is None:
                fence = current
        offset += len(line)
    if offset < len(text) and fence:
        spans.append((offset, len(text)))

    # Inline code, URLs, Markdown link destinations, tags, and common template
    # placeholders. False-positive protection is safer than editing an opaque
    # token; users can handle such spans manually.
    protected_patterns = (
        re.compile(r"(`+)[^\n]*?\1"),
        re.compile(r"https?://[^\s)>]+"),
        re.compile(r"(?<=\]\()[^)\n]+"),
        re.compile(r"</?[A-Za-z][^>\n]*>"),
        re.compile(r"\{\{[^{}\n]*\}\}|\$\{[^{}\n]*\}|\{[A-Za-z_][^{}\n]*\}"),
    )
    for pattern in protected_patterns:
        spans.extend((match.start(), match.end()) for match in pattern.finditer(text))

    merged: list[list[int]] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(start, end) for start, end in merged]


def _is_protected(start: int, end: int, ranges: list[tuple[int, int]]) -> bool:
    return any(start < protected_end and end > protected_start
               for protected_start, protected_end in ranges)


def _mechanical_patterns(language: str) -> Iterable[tuple[str, re.Pattern[str], str, object]]:
    yield (
        "number-unit-space",
        re.compile(rf"(?P<number>\d(?:[\d.,]*\d)?) (?P<unit>{UNIT_PATTERN})(?![\w°])"),
        "Use a nonbreaking space between a number and its unit.",
        lambda m: f"{m.group('number')}{NBSP}{m.group('unit')}",
    )
    yield (
        "initial-name-space",
        re.compile(r"(?<!\w)(?P<initial>[A-ZА-ЯЁ])\. (?P<name>[A-ZА-ЯЁ][A-Za-zА-Яа-яЁё-]+)"),
        "Keep an initial with the following name using a nonbreaking space.",
        lambda m: f"{m.group('initial')}.{NBSP}{m.group('name')}",
    )
    yield (
        "space-before-punctuation",
        re.compile(r"[ \t]+(?=[,.;:!?])"),
        "Remove horizontal space before punctuation.",
        lambda _m: "",
    )
    if language == "en":
        yield (
            "title-name-space",
            re.compile(r"(?<!\w)(?P<title>Mr|Mrs|Ms|Dr|Prof)\. (?P<name>[A-Z][A-Za-z'-]+)"),
            "Keep an English title with the following name using a nonbreaking space.",
            lambda m: f"{m.group('title')}.{NBSP}{m.group('name')}",
        )
        yield (
            "number-percent-space",
            re.compile(r"(?P<number>\d(?:[\d.,]*\d)?)[ \u00a0]+%(?!\w)"),
            "English editorial standards set the percent sign closed to the number.",
            lambda m: f"{m.group('number')}%",
        )
    else:
        yield (
            "number-percent-space",
            re.compile(r"(?P<number>\d(?:[\d.,]*\d)?) %(?!\w)"),
            "Russian typography uses a nonbreaking space before the percent sign.",
            lambda m: f"{m.group('number')}{NBSP}%",
        )
        yield (
            "short-word-space",
            re.compile(rf"(?<![\w-])(?P<word>{RU_SHORT_PATTERN}) (?=[A-Za-zА-Яа-яЁё0-9])", re.I),
            "Keep a short Russian function word with the following word.",
            lambda m: f"{m.group('word')}{NBSP}",
        )


def mechanical_findings(text: str, language: str) -> list[Finding]:
    findings: list[Finding] = []
    protected = _protected_ranges(text)
    for rule, pattern, message, replacement_fn in _mechanical_patterns(language):
        for match in pattern.finditer(text):
            if _is_protected(match.start(), match.end(), protected):
                continue
            findings.append(_finding(text, match, "mechanical", rule, message,
                                     replacement_fn(match)))

    for pattern, rule, message, replacement in (
        (re.compile("\ufeff"), "embedded-bom", "Remove the byte-order mark from text.", ""),
        (re.compile("[\u200b\u2060]"), "invisible-character",
         "Remove an invisible zero-width character.", ""),
        (re.compile(r"[ \t]+(?=\n|$)"), "trailing-whitespace",
         "Remove trailing horizontal whitespace.", ""),
    ):
        for match in pattern.finditer(text):
            if _is_protected(match.start(), match.end(), protected):
                continue
            findings.append(_finding(text, match, "mechanical", rule, message, replacement))
    return sorted(findings, key=lambda f: (f.line, f.column, f.rule))


def editorial_findings(text: str, language: str, standard: str) -> list[Finding]:
    findings: list[Finding] = []
    protected = _protected_ranges(text)
    for char, message in SUSPICIOUS_SYMBOLS.items():
        for match in re.finditer(re.escape(char), text):
            if _is_protected(match.start(), match.end(), protected):
                continue
            findings.append(_finding(text, match, "editorial", "suspicious-symbol", message))

    for token, message in (
        ("�", "Replacement character indicates damaged or undecodable text."),
        ("â€”", "Mojibake resembles an em dash; verify the source encoding before replacing it."),
        ("â€“", "Mojibake resembles an en dash; verify the source encoding before replacing it."),
        ("&nbsp;", "HTML entity found in plain text; confirm the target format before decoding it."),
        (r"\u00A0", "Literal Unicode escape found in reader-facing text; confirm the target format before decoding it."),
    ):
        for match in re.finditer(re.escape(token), text):
            if _is_protected(match.start(), match.end(), protected):
                continue
            findings.append(_finding(text, match, "editorial", "encoding-artifact", message))

    for match in re.finditer("—", text):
        if _is_protected(match.start(), match.end(), protected):
            continue
        findings.append(_finding(
            text, match, "editorial", "dash-style",
            f"Confirm em-dash use and spacing against the {standard} standard; do not normalize blindly.",
        ))

    for pattern, message in SPELLING[language]:
        for match in pattern.finditer(text):
            if _is_protected(match.start(), match.end(), protected):
                continue
            findings.append(_finding(text, match, "editorial", "spelling", message))

    repeated = re.compile(r"\b(?P<word>[A-Za-zА-Яа-яЁё]{2,})\s+(?P=word)\b", re.I)
    for match in repeated.finditer(text):
        if _is_protected(match.start(), match.end(), protected):
            continue
        findings.append(_finding(
            text, match, "editorial", "repeated-word",
            "Repeated word; confirm whether repetition is intentional.",
        ))
    return sorted(findings, key=lambda f: (f.line, f.column, f.rule))


def format_mechanical(text: str, language: str) -> tuple[str, list[Finding]]:
    findings = mechanical_findings(text, language)
    formatted = text
    # Apply the same non-overlapping pattern pipeline used for reporting. Some
    # matches can shift after an earlier substitution, so replacement occurs by
    # rule, not by stale offsets.
    for _rule, pattern, _message, replacement_fn in _mechanical_patterns(language):
        protected = _protected_ranges(formatted)
        formatted = pattern.sub(
            lambda match: match.group(0) if _is_protected(
                match.start(), match.end(), protected) else replacement_fn(match),
            formatted,
        )
    for pattern in (re.compile("[\ufeff\u200b\u2060]"), re.compile(r"[ \t]+(?=\n|$)")):
        protected = _protected_ranges(formatted)
        formatted = pattern.sub(
            lambda match: match.group(0) if _is_protected(
                match.start(), match.end(), protected) else "",
            formatted,
        )
    return formatted, findings


def report(text: str, language: str, standard: str) -> dict[str, object]:
    mechanical = mechanical_findings(text, language)
    editorial = editorial_findings(text, language, standard)
    return {
        "language": language,
        "standard": standard,
        "mechanical": [asdict(item) for item in mechanical],
        "editorial": [asdict(item) for item in editorial],
        "summary": {"mechanical": len(mechanical), "editorial": len(editorial)},
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check or conservatively format English/Russian plain text without modifying the source."
    )
    parser.add_argument("command", choices=("check", "format"))
    parser.add_argument("source", nargs="?", default="-", help="input file, or -/omitted for stdin")
    parser.add_argument("--language", choices=tuple(STANDARDS), required=True)
    parser.add_argument("--standard", required=True,
                        help="en: chicago|new-harts|ap; ru: lopatin|milchin|gost")
    return parser


def _read_source(source: str) -> str:
    if source == "-":
        return sys.stdin.read()
    return pathlib.Path(source).read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    # `source` is optional for stdin, so ordinary argparse parsing rejects the
    # conventional `check --language en --standard chicago file.txt` order.
    # Intermixed parsing accepts that form as well as `check file.txt --...`.
    args = parser.parse_intermixed_args(argv)
    allowed = STANDARDS[args.language]
    if args.standard not in allowed:
        parser.error(
            f"standard {args.standard!r} is not valid for {args.language}; "
            f"choose one of: {', '.join(allowed)}"
        )
    try:
        text = _read_source(args.source)
    except (OSError, UnicodeError) as exc:
        print(f"typography: cannot read {args.source!r}: {exc}", file=sys.stderr)
        return 2

    if args.command == "check":
        result = report(text, args.language, args.standard)
        json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 1 if result["summary"]["mechanical"] else 0

    formatted, applied = format_mechanical(text, args.language)
    sys.stdout.write(formatted)
    diagnostic = {
        "language": args.language,
        "standard": args.standard,
        "applied_mechanical": len(applied),
        "editorial": [asdict(item) for item in editorial_findings(formatted, args.language, args.standard)],
    }
    print(json.dumps(diagnostic, ensure_ascii=False), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
