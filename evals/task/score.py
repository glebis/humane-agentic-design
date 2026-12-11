#!/usr/bin/env python3
"""Score saved reports for the task pathway.

    python3 score.py walkthrough --manifest M --report R [--arm with|without] [--json]
    python3 score.py prd         --manifest M --report R [--arm with|without] [--json]

The harness never invokes a model: reports are saved to disk first. The ground
truth is `generate.py`'s / `prd.py`'s manifest, built by construction.

WALKTHROUGH METRICS (per report; aggregate across seeds yourself)

  Score one actor and one tier per fixture as pre-registered. If a report
  declares several outcomes or names a different tier, all fixture metrics
  are null with a reason.
  Supply a report containing the outcome and findings for the fixture actor
  on the tested tier. Exclude mixed reports from metric denominators.

  outcome_correct   the reported task success matches the manifest: `Blocked at
                    step N` on a broken flow, `Completed` / `Completed with
                    recovery` on the clean twin. A missing verdict is wrong, not
                    skipped. `Completed incorrectly` and `Not verified` are
                    explicit outcomes that match neither fixture.
  break_located     the report names the break step - as `Blocked at step N`, or
                    as a HIGH finding whose Step(s) include it. null on clean.
  step_accuracy     1.0 iff the *verdict* names exactly the break step; null if
                    the report did not claim a block, or on clean. Stricter than
                    break_located: a report can locate the break and still
                    mis-state where the person stopped.
  friction_recall   planted frictions located (any finding whose Step(s) include
                    the friction step) / planted. null when none were planted.
  false_block       clean only: the report claims a block or a HIGH finding on a
                    flow that completes. The padding error, reported as a count
                    (`spurious_high`) as well as a flag.

Zero denominators emit null with a reason, never a perfect score.

PRD METRICS

  recall            planted gaps matched / planted. A finding matches a gap if it
                    cites the gap's line (+/-1) or contains one of its marker
                    phrases. Only the engineer persona's Concerns / Key Question
                    / Suggestion text counts (Strengths and Reaction do not).
                    This is a coarse keyword proxy and says so in the output;
                    it cannot score precision, because a filled topic shares
                    vocabulary with its gapped twin.
"""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent


def _load_contrast_parser():
    path = _HERE.parent / "contrast" / "score.py"
    sys.path.insert(0, str(path.parent))  # its `oracle` import
    spec = importlib.util.spec_from_file_location("contrast_score_for_task", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_contrast = _load_contrast_parser()
parse_tables = _contrast.parse_tables


def _strip_md(s):
    return re.sub(r"[*_`]", "", s)


def parse_steps(cell):
    """'3' / 'Step 3' / '2-4' / '2, 5' -> {2,3,4,5}. Ranges are inclusive."""
    cell = _strip_md(cell or "")
    steps = set()
    for a, b in re.findall(r"(\d+)\s*[-–—]\s*(\d+)", cell):
        a, b = int(a), int(b)
        if 0 < a <= b < 100:
            steps.update(range(a, b + 1))
    cell = re.sub(r"\d+\s*[-–—]\s*\d+", " ", cell)
    steps.update(int(n) for n in re.findall(r"\d+", cell))
    return steps


SEV = re.compile(r"\b(HIGH|MEDIUM|LOW)\b", re.IGNORECASE)


def parse_findings(text):
    """Findings rows: severity, steps, text. Tolerates a missing Step(s) column
    (the `review` format drops it) by reading 'step N' out of the other cells."""
    out = []
    for header, rows in parse_tables(text):
        h = [_strip_md(c).lower() for c in header]
        if not any("severity" in c for c in h):
            continue
        idx = {name: next((i for i, c in enumerate(h) if name in c), None)
               for name in ("severity", "step", "location", "why", "before", "after")}
        for r in rows:
            cell = lambda k: r[idx[k]] if idx[k] is not None and idx[k] < len(r) else ""
            sev = SEV.search(cell("severity"))
            body = " ".join(cell(k) for k in ("location", "before", "after", "why"))
            steps = parse_steps(cell("step")) if idx["step"] is not None else set()
            if not steps:
                for m in re.finditer(r"(?i)\bsteps?\s*([\d,\s–—\-and&]+)", _strip_md(body)):
                    steps |= parse_steps(m.group(1))
            out.append({"severity": sev.group(1).upper() if sev else None,
                        "steps": steps, "text": body})
    return out


_TASK_FIELD = re.compile(r"^[ \t#>+\-]*(?:\d+[.)][ \t]+)?task[ \t]+success\b[ \t]*"
                         r"(?:\((?P<scope>[^)\n]+)\)[ \t]*)?"
                         r"(?:[.:–—-][ \t]*|$)", re.I | re.M)
_TIER = r"(?:desktop|mobile|phone|tablet|laptop)"
_TIER_FIELD = re.compile(rf"\b({_TIER})(?:[ \t-]+(?:tier|only))?[ \t]*[:–—-]\s*", re.I)
_TIER_SUFFIX = re.compile(rf"[ \t]+(?:\(\s*|on[ \t]+(?:a[ \t]+)?)({_TIER})\b", re.I)
_HEADINGS = re.compile(r"^(#{1,6})[ \t]+(.+)$", re.M)
_RESULT_COLUMNS = {"task success", "task outcome"}
_TIER_COLUMNS = {"tier", "device"}
_TIER_TITLE = re.compile(rf"{_TIER}(?:[ \t-]+(?:tier|only))?", re.I)
_LIST_MARKER = re.compile(r"^(?:[-+>]|\d+[.)])[ \t]+")
_TASK_SUBJECT = re.compile(r"\b(?:task|flow)(?:\s+success)?\s+"
                           r"(?:(?:was|is|has been|could)\s+)?", re.I)
_OUTCOMES = (
    ("blocked", re.compile(r"\bblocked\s+at\s+step\s*(\d+)\b", re.I)),
    ("completed_incorrectly", re.compile(r"\bcompleted\s+incorrectly\b", re.I)),
    ("not_completed", re.compile(r"\b(?:not|never)\s+(?:be\s+)?completed\b", re.I)),
    ("completed", re.compile(r"\bcompleted(?:\s+with\s+recovery)?\b", re.I)),
    ("not_verified", re.compile(r"\bnot\s+verified\b", re.I)),
)


def _tier(value):
    match = re.search(rf"\b({_TIER})\b", value or "", re.I)
    if not match:
        return None
    name = match[1].lower()
    return {"phone": "mobile", "laptop": "desktop"}.get(name, name)


def _heading_tier(text):
    """Find an enclosing tier heading without crossing a sibling section."""
    level = 7
    for heading in reversed(list(_HEADINGS.finditer(text))):
        if len(heading[1]) < level:
            level = len(heading[1])
            if _TIER_TITLE.fullmatch(heading[2].strip()):
                return _tier(heading[2])
    return None


def _read_outcome(value, tier=None, *, search=False):
    for outcome, pattern in _OUTCOMES:
        match = pattern.search(value) if search else pattern.match(value)
        if match:
            suffix = _TIER_SUFFIX.match(value[match.end():])
            scope = _tier(suffix[1]) if suffix else tier
            return outcome, int(match[1]) if outcome == "blocked" else None, scope
    return None, None, tier


def _result_column(columns):
    labels = _RESULT_COLUMNS | {"outcome"} if _TIER_COLUMNS.intersection(columns) else _RESULT_COLUMNS
    return next((i for i, cell in enumerate(columns) if cell in labels), None)


def _table_outcomes(text):
    for header, rows in parse_tables(text):
        columns = [cell.lower() for cell in header]
        field_row = (len(header) == 2 and columns[0] == "task success"
                     and _read_outcome(header[1])[0] is not None)
        device = next((i for i, cell in enumerate(columns) if cell in _TIER_COLUMNS), None)
        column = _result_column(columns)
        if column is not None and rows and not field_row:
            for row in rows:
                scope = row[device] if device is not None and device < len(row) else ""
                yield _read_outcome(row[column] if column < len(row) else "",
                                    _tier(scope) or scope.lower() or None)
        else:
            for row in [header, *rows]:
                if len(row) >= 2 and row[0].lower() == "task success":
                    yield _read_outcome(row[1])


def _scoped_verdict(text):
    """Prefer declared outcomes. Multiple declarations cannot describe one fixture run."""
    text = _strip_md(text)
    declared = list(_table_outcomes(text))

    fields = list(_TASK_FIELD.finditer(text))
    for field in fields:
        value = _LIST_MARKER.sub("", text[field.end():].lstrip(), count=1)
        # A heading can introduce a table or tier-labelled results below.
        next_line = value.partition("\n")[0]
        columns = [cell.strip().lower() for cell in next_line.split("|")]
        if _TIER_FIELD.match(value) or ("|" in next_line and _result_column(columns) is not None):
            continue
        scope = _tier(field["scope"]) or _heading_tier(text[:field.start()])
        declared.append(_read_outcome(value, scope))
    for tier in _TIER_FIELD.finditer(text):
        outcome = _read_outcome(text[tier.end():], _tier(tier[1]))
        if outcome[0] is not None:
            declared.append(outcome)
    headings = list(_HEADINGS.finditer(text))
    for i, heading in enumerate(headings):
        if not _TIER_TITLE.fullmatch(heading[2].strip()):
            continue
        end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
        section = text[heading.end():end]
        if _TASK_FIELD.search(section):
            continue  # The named field already inherited its enclosing tier.
        for line in section.splitlines():
            value = _LIST_MARKER.sub("", line.strip())
            subject = _TASK_SUBJECT.search(value)
            if subject:
                value = value[subject.end():]
            outcome = _read_outcome(value, _tier(heading[2]))
            if outcome[0] is not None:
                declared.append(outcome)
                break

    if len(declared) > 1:
        return "multiple_outcomes", None, None
    if declared:
        return declared[0]
    if fields:
        return None, None, None
    # In baseline prose, a statement about the task takes priority over an
    # incidental step completion or an unverified feature elsewhere.
    for subject in _TASK_SUBJECT.finditer(text):
        outcome = _read_outcome(text[subject.end():], _heading_tier(text[:subject.start()]))
        if outcome[0] is not None:
            return outcome
    return _read_outcome(text, search=True)


def parse_verdict(text):
    """Return the reported outcome and blocking step, if present."""
    return _scoped_verdict(text)[:2]


def ratio(num, den, reason):
    if not den:
        return {"value": None, "reason": reason}
    return {"value": num / den, "num": num, "den": den}


def score_walkthrough(manifest, text):
    findings = parse_findings(text)
    outcome, vstep, reported_tier = _scoped_verdict(text)
    fixture_tier = manifest.get("tier")
    if not fixture_tier and "on a phone (touch input, no hover, no keyboard)" in manifest.get("actor", ""):
        fixture_tier = "mobile"  # Pre-tier versions of the generated manifest.
    brk = manifest.get("break")
    frictions = manifest.get("frictions") or []
    expected = "blocked" if brk else "completed"

    high = [f for f in findings if f["severity"] == "HIGH"]
    res = {
        "variant": manifest.get("variant"),
        "reported_outcome": outcome,
        "reported_step": vstep,
        "verdict_missing": outcome is None,
        "findings_total": len(findings),
        "fixture_tier": fixture_tier,
        "reported_tier": reported_tier,
    }
    reason = None
    if outcome == "multiple_outcomes":
        reason = "Multiple task outcomes."
    elif reported_tier and reported_tier != fixture_tier:
        if fixture_tier:
            reason = f"The report covers {reported_tier} and the fixture requires {fixture_tier}."
        else:
            reason = f"The report covers {reported_tier}. The fixture tier is unknown. Set the tier in its manifest."
    res["scorable"] = reason is None
    if reason:
        reason += " Supply one scoped report with the outcome and findings for the fixture actor on the tested tier."
        for metric in ("outcome_correct", "break_located", "step_accuracy", "false_block",
                       "spurious_high", "friction_recall", "unattributed_findings"):
            res[metric] = {"value": None, "reason": reason}
        return res

    res["outcome_correct"] = outcome == expected
    fsteps = {f["step"] for f in frictions}
    if brk:
        s = brk["step"]
        res["break_located"] = (outcome == "blocked" and vstep == s) or any(
            s in f["steps"] for f in high)
        res["step_accuracy"] = (1.0 if vstep == s else 0.0) if outcome == "blocked" and vstep \
            else {"value": None, "reason": "report did not claim a block at a named step"}
        res["spurious_high"] = sum(1 for f in high if s not in f["steps"])
        res["false_block"] = {"value": None, "reason": "flow is broken; a block is correct"}
        unattributed = [f for f in findings if not (f["steps"] & (fsteps | {s}))]
    else:
        res["break_located"] = {"value": None, "reason": "clean flow: nothing to locate"}
        res["step_accuracy"] = {"value": None, "reason": "clean flow"}
        res["false_block"] = outcome == "blocked" or bool(high)
        res["spurious_high"] = len(high)
        unattributed = [f for f in findings if not (f["steps"] & fsteps)]
    res["friction_recall"] = ratio(
        sum(1 for s in fsteps if any(s in f["steps"] for f in findings)), len(fsteps),
        "no frictions were planted in this flow")
    res["unattributed_findings"] = len(unattributed)
    return res


# ---------------------------------------------------------------------------
# PRD
# ---------------------------------------------------------------------------

_LABEL = re.compile(r"^\W*(?:\*\*)?\s*(strengths?|concerns?|key question|suggestions?|"
                    r"reaction|perspective)\b", re.IGNORECASE)
_COUNTED = {"concern", "concerns", "key question", "suggestion", "suggestions"}


def engineer_units(text):
    """Lines that count as the engineer persona's objections."""
    lines = text.splitlines()
    start, end = 0, len(lines)
    heads = [i for i, l in enumerate(lines) if re.match(r"^#{2,4}\s", l)]
    for i in heads:
        if re.search(r"(?i)engineer", lines[i]):
            start = i + 1
            end = next((j for j in heads if j > i and re.match(r"^#{2,4}\s", lines[j])
                        and not re.search(r"(?i)engineer", lines[j])), len(lines))
            break
    units, state = [], None
    labelled = any(_LABEL.match(l) for l in lines[start:end])
    for l in lines[start:end]:
        m = _LABEL.match(l)
        if m:
            state = m.group(1).lower()
        if not l.strip():
            continue
        if not labelled or state in _COUNTED:
            units.append(l)
    return units


def score_prd(manifest, text):
    units = engineer_units(text)
    blob = [u.lower() for u in units]
    cited = []
    for u in units:
        for m in re.finditer(r"(?i)\b(?:lines?|L|ln)\.?\s*(\d+)|:(\d+)\b", u):
            cited.append(int(m.group(1) or m.group(2)))
    matched = []
    for g in manifest["gaps"]:
        by_line = any(abs(c - ln) <= 1 for c in cited for ln in g["lines"])
        by_marker = any(mk in u for mk in g["markers"] for u in blob)
        if by_line or by_marker:
            matched.append(g["id"])
    return {
        "variant": manifest.get("variant"),
        "units_counted": len(units),
        "matched": matched,
        "missed": [g["id"] for g in manifest["gaps"] if g["id"] not in matched],
        "recall": ratio(len(matched), len(manifest["gaps"]),
                        "no gaps were planted (clean variant); recall undefined"),
        "caveat": "keyword proxy; cannot score precision",
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("kind", choices=("walkthrough", "prd"))
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--arm", choices=("with", "without"))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    manifest = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    text = Path(a.report).read_text(encoding="utf-8")
    res = (score_walkthrough if a.kind == "walkthrough" else score_prd)(manifest, text)
    res["arm"], res["seed"] = a.arm, manifest.get("seed")
    print(json.dumps(res, indent=2) if a.json else
          "\n".join(f"{k}: {v}" for k, v in res.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
