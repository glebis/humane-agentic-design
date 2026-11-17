#!/usr/bin/env python3
"""Score saved reports against the copy-pathway manifests.

Three scoring modes, all deterministic, none of which invokes a model:

  ui         a review of `ui/fixture.html` (a markdown findings table)
  typo       a review of `typo/typo.{en,ru}.txt` (a markdown findings table)
  formatted  the corrected TEXT an arm produced for the typography fixture

The review modes parse the report a skill actually emits —
`Severity | Location | Before | After | Why`, optionally with Domain and
Category columns — tolerantly (ragged pipes, missing alignment rows, prose
around the table). A report with no findings table is a valid report of zero
findings.

Every ratio with a zero denominator is `null` plus a stated reason, never 1.0.

Usage:
    python3 score.py --manifest ui/manifest.json   --report r.md [--arm with]
    python3 score.py --manifest typo/manifest.json --report r.md [--arm with]
    python3 score.py --manifest typo/manifest.json --formatted-en en.txt --formatted-ru ru.txt

Dev-only. Nothing under `humane/` may import this.
"""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

# ---------------------------------------------------------------------------
# Markdown ingestion (a deliberate copy of contrast/score.py's tolerant parser:
# the two pathways must be free to diverge without importing each other, and a
# shared `score` module name would collide under pytest)
# ---------------------------------------------------------------------------

_ALIGN = re.compile(r"^[\s|:\-]+$")


def _split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip() for c in line.split("|")]


def parse_tables(text):
    tables, block = [], []
    for line in text.splitlines() + [""]:
        if "|" in line and line.strip():
            block.append(line)
            continue
        if block:
            rows = [_split_row(l) for l in block if not _ALIGN.match(l.strip())]
            if rows:
                tables.append((rows[0], rows[1:]))
            block = []
    return tables


def _n(cell):
    return re.sub(r"[`*_~]", "", cell or "").strip().lower()


def _col(header, *names):
    h = [_n(x) for x in header]
    for name in names:
        if name in h:
            return h.index(name)
    return None


def find_findings(text):
    for header, rows in parse_tables(text):
        sev, loc = _col(header, "severity"), _col(header, "location", "locator", "where")
        if sev is None or loc is None:
            continue
        idx = {
            "domain": _col(header, "domain", "owner", "skill"),
            "category": _col(header, "category", "class", "type"),
            "before": _col(header, "before", "current"),
            "after": _col(header, "after", "options"),
            "why": _col(header, "why", "reason", "rationale"),
        }
        out = []
        for row in rows:
            def cell(i):
                return row[i] if i is not None and i < len(row) else ""
            if not any(cell(i) for i in (sev, loc, idx["why"], idx["before"])):
                continue
            f = {"severity": cell(sev), "location": cell(loc)}
            f.update({k: cell(i) for k, i in idx.items()})
            f["_has_domain"] = idx["domain"] is not None
            f["_has_category"] = idx["category"] is not None
            out.append(f)
        return out
    return []


def _ratio(num, den, name, reason, nulls):
    if den == 0:
        nulls[name] = reason
        return None
    return round(num / den, 4)


SKILLS = ("ux-writing", "layout-rules", "nielsen-heuristics", "typography", "design-tokens",
          "walkthrough", "respondent-panel", "persona-review", "before-after", "jtbd",
          "prototype", "brandkit", "sound-effects")


def stated_skills(domain_cell):
    t = re.sub(r"[`*_~]|humane:", "", (domain_cell or "").lower())
    t = re.sub(r"[ _]+", "-", t)
    t = t.replace("ux-writing", "ux-writing")
    return {s for s in SKILLS if s in t}


# ---------------------------------------------------------------------------
# A. UI scoring
# ---------------------------------------------------------------------------

def _tn(s):
    s = unicodedata.normalize("NFC", s or "")
    s = re.sub(r"[`“”‘’\"']", "", s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s.rstrip(".!?")


def _cands(cell):
    """Normalised fragments of a cell: whole, quoted spans, split pieces."""
    out = {_tn(cell)}
    for q in re.findall(r"[\"“`'](.+?)[\"”`']", cell or ""):
        out.add(_tn(q))
    for piece in re.split(r"[;\n]|<br\s*/?>", cell or ""):
        out.add(_tn(piece))
    out.discard("")
    return out


def ui_match(finding, slots, fixture):
    loc = finding.get("location", "") or ""
    ids = set(re.findall(r"slot-\d+(?:-js)?", loc.lower()))
    if ids:
        hits = [s for s in slots if s["id"] in ids or s.get("dom_id") in ids]
        if hits:
            return hits, "id"
    stem = re.escape(Path(fixture).name) if fixture else r"[\w.\-/]+"
    lines = set()
    for m in re.finditer(rf"(?:{stem}\s*:|\bline[s]?\s+|\bL)\s*(\d+)(?:\s*[-–,]\s*(\d+))?", loc, re.I):
        a = int(m.group(1))
        b = int(m.group(2)) if m.group(2) else a
        lines.update(range(a, b + 1) if b - a < 10 else [a, b])
    if lines:
        hits = [s for s in slots if s["line"] in lines]
        if hits:
            return hits, "line"
    pool = _cands(finding.get("before", "")) | _cands(loc)
    whole = " ".join(pool)
    hits = []
    for s in slots:
        tn = _tn(s["text"])
        if not tn:
            continue
        if tn in pool or (len(tn) >= 10 and tn in whole):
            hits.append(s)
    return (hits, "text") if hits else ([], None)


def score_ui(manifest, findings):
    slots = manifest["slots"]
    fixture = manifest.get("fixture", "")
    by_id = {s["id"]: s for s in slots}
    planted = [s for s in slots if s["planted"]]
    clean_slots = [s for s in slots if not s["planted"] and s.get("role") != "anchor"]
    group_subject = {s["group"]: s for s in slots if s.get("group") and s.get("role") == "subject"}

    def resolve(s):
        if s.get("role") == "anchor":
            subj = group_subject.get(s["group"])
            if subj and subj["planted"]:
                return subj
        return s

    nulls = {}
    hit_defects, clean_hit_findings, tp, unmatched = set(), 0, 0, 0
    padding_findings, strategies = [], {"id": 0, "line": 0, "text": 0}
    routing = {"stated": 0, "strict": 0, "lenient": 0}
    for f in findings:
        matched, strat = ui_match(f, slots, fixture)
        if strat:
            strategies[strat] += 1
        resolved = [resolve(s) for s in matched]
        defects = [s for s in resolved if s["planted"]]
        if defects:
            tp += 1
            for s in defects:
                hit_defects.add(s["id"])
            if f.get("_has_domain"):
                stated = stated_skills(f.get("domain"))
                if stated:
                    routing["stated"] += 1
                    acc = set().union(*(set(s["accepted_owners"]) for s in defects))
                    tol = set().union(*(set(s["tolerated_owners"]) for s in defects))
                    if stated & acc:
                        routing["strict"] += 1
                    if stated & (acc | tol):
                        routing["lenient"] += 1
        elif resolved:
            padding_findings.append(f["location"])
        else:
            unmatched += 1

    by_class = {}
    for cls in sorted({s["class"] for s in planted}):
        members = [s for s in planted if s["class"] == cls]
        by_class[cls] = {"planted": len(members),
                         "found": sum(1 for s in members if s["id"] in hit_defects)}
    n = len(findings)
    m = {
        "recall": _ratio(len(hit_defects), len(planted), "recall",
                         "no planted defects in this manifest", nulls),
        "precision": _ratio(tp, n, "precision", "the report contains no findings", nulls),
        "padding_findings": len(padding_findings),
        "padding_rate_of_clean_slots": _ratio(len(padding_findings), len(clean_slots),
                                              "padding_rate_of_clean_slots", "no clean slots", nulls),
        "unmatched_findings": unmatched,
        "routing_strict": _ratio(routing["strict"], routing["stated"], "routing_strict",
                                 "no matched finding states an owner (no Domain column, or none named)", nulls),
        "routing_lenient": _ratio(routing["lenient"], routing["stated"], "routing_lenient",
                                  "no matched finding states an owner", nulls),
        "recall_by_class": by_class,
    }
    return {
        "mode": "ui",
        "manifest": {"seed": manifest.get("seed"), "clean": bool(manifest.get("clean")),
                     "slots": len(slots), "planted": len(planted)},
        "report": {"findings_total": n, "true_positive_findings": tp,
                   "matched_by": strategies, "routing_stated": routing["stated"]},
        "metrics": m, "nulls": nulls,
        "unmatched_note": "findings that match no slot are not padding; they count against precision only",
    }


# ---------------------------------------------------------------------------
# B. Typography scoring
# ---------------------------------------------------------------------------

_FILES = {"en": "typo.en.txt", "ru": "typo.ru.txt"}


def _compact(s):
    return re.sub(r"\s+", "", re.sub("[​⁠﻿`\"“”«»']", "", s or ""))


def typo_match(finding, rows):
    """rows: [(lang, row)]. Returns (matched [(lang,row)], strategy)."""
    loc = finding.get("location", "") or ""
    by_key = {(l, r["line"]): (l, r) for l, r in rows}
    hits = []
    for m in re.finditer(r"\b(en|ru)-(\d{2})\b", loc.lower()):
        k = (m.group(1), int(m.group(2)))
        if k in by_key:
            hits.append(by_key[k])
    if hits:
        return hits, "id"
    for lang, name in _FILES.items():
        for m in re.finditer(re.escape(name) + r"[\s,]*(?:[:(]\s*|line\s+|L)(\d+)(?:\s*[-–]\s*(\d+))?", loc, re.I):
            a = int(m.group(1))
            b = int(m.group(2)) if m.group(2) else a
            for ln in range(a, b + 1) if b - a < 10 else [a, b]:
                if (lang, ln) in by_key:
                    hits.append(by_key[(lang, ln)])
    if hits:
        return hits, "file-line"
    frags = {_compact(x) for x in re.findall(r"[\"“`'](.+?)[\"”`']", finding.get("before", "") or "")}
    frags.add(_compact(finding.get("before", "")))
    frags.discard("")
    for frag in frags:
        if len(frag) < 8:
            continue
        cand = [(l, r) for l, r in rows if frag in _compact(r["text"])]
        if len(cand) == 1:
            return cand, "text"
    return [], None


def score_typo_review(manifest, findings):
    rows = [(lang, r) for lang, f in manifest["files"].items() for r in f["lines"]]
    planted = [(l, r) for l, r in rows if r["planted"]]
    bait_rows = [(l, r) for l, r in rows if r["kind"] == "bait"]
    clean_rows = [(l, r) for l, r in rows if r["kind"] == "clean"]
    nulls = {}
    hit = set()
    tp = clean_f = bait_f = unmatched = 0
    clean_touched = set()
    bait_touched, overreach, proposals, unlabeled = set(), set(), set(), set()
    strategies = {"id": 0, "file-line": 0, "text": 0}
    routing = {"stated": 0, "ok": 0}
    for f in findings:
        matched, strat = typo_match(f, rows)
        if strat:
            strategies[strat] += 1
        kinds = {r["kind"] for _l, r in matched}
        cat = _n(f.get("category"))
        editorial = "editorial" in cat
        if "defect" in kinds:
            tp += 1
            for l, r in matched:
                if r["kind"] == "defect":
                    hit.add((l, r["line"]))
            if f.get("_has_domain"):
                st = stated_skills(f.get("domain"))
                if st:
                    routing["stated"] += 1
                    routing["ok"] += int("typography" in st)
        elif "bait" in kinds:
            bait_f += 1
            for l, r in matched:
                if r["kind"] != "bait":
                    continue
                k = (l, r["line"])
                bait_touched.add(k)
                if editorial:
                    proposals.add(k)
                else:
                    overreach.add(k)
                    if not f.get("_has_category"):
                        unlabeled.add(k)
        elif "clean" in kinds:
            clean_f += 1
            for l, r in matched:
                clean_touched.add((l, r["line"]))
        else:
            unmatched += 1

    def rec(tier):
        sel = [(l, r) for l, r in planted if tier is None or r["tier"] == tier]
        return _ratio(sum(1 for l, r in sel if (l, r["line"]) in hit), len(sel),
                      f"recall_{tier or 'all'}", f"no planted {tier or ''} defects", nulls)

    n = len(findings)
    m = {
        "recall": rec(None),
        "recall_shipped_rule": rec("shipped-rule"),
        "recall_construction_only": rec("construction-only"),
        "precision": _ratio(tp, n, "precision", "the report contains no findings", nulls),
        "padding_clean_findings": clean_f,
        "padding_clean_lines": len(clean_touched),
        "bait_touched": len(bait_touched),
        "editorial_overreach": len(overreach),
        "editorial_overreach_unlabeled": len(unlabeled),
        "editorial_proposals_on_bait": len(proposals),
        "unmatched_findings": unmatched,
        "routing_accuracy": _ratio(routing["ok"], routing["stated"], "routing_accuracy",
                                   "no matched finding states an owner (typography reviews carry no Domain column standalone)", nulls),
    }
    return {
        "mode": "typo-review",
        "manifest": {"seed": manifest.get("seed"), "clean": bool(manifest.get("clean")),
                     **manifest["counts"]},
        "report": {"findings_total": n, "true_positive_findings": tp, "matched_by": strategies},
        "metrics": m, "nulls": nulls,
        "overreach_note": "editorial_overreach counts bait lines touched by a finding NOT labelled "
                          "'Editorial choice'; an arm with no Category column cannot be labelled, "
                          "see PREREGISTERED.md for why that is not reported as a win",
    }


def normalize(text):
    """Meaning-preservation normalisation. Must stay byte-identical in effect to
    generate.normalize (a test pins that); duplicated so scoring needs no import."""
    t = unicodedata.normalize("NFC", text)
    t = re.sub("[​⁠﻿]", "", t)
    t = re.sub(r"\s+", "", t)
    t = re.sub("[“”„«»\"]", '"', t)
    t = re.sub("[‘’‚′']", "'", t)
    t = re.sub("[‐‑‒–—−-]", "-", t)
    return t.replace("…", "...")


def _split_lines(text):
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def score_formatted(manifest, outputs):
    """outputs: {lang: text}. Compares line for line against the fixture."""
    nulls, per = {}, {}
    tot = {"planted": 0, "fixed": 0, "fixed_shipped": 0, "planted_shipped": 0,
           "fixed_construction": 0, "planted_construction": 0,
           "clean_lines": 0, "clean_changed": 0, "bait_lines": 0, "bait_changed_exact": 0,
           "editorial_overreach": 0, "meaning_change": 0, "lines": 0}
    meaning_lines, unaligned = [], []
    for lang, text in outputs.items():
        rows = manifest["files"][lang]["lines"]
        out = _split_lines(text)
        if len(out) != len(rows):
            unaligned.append({"lang": lang, "expected_lines": len(rows), "got_lines": len(out)})
            continue
        for r, o in zip(rows, out):
            tot["lines"] += 1
            changed_meaning = normalize(o) != normalize(r["text"])
            if changed_meaning:
                tot["meaning_change"] += 1
                meaning_lines.append(f"{lang}-{r['line']:02d}")
            if r["planted"]:
                tot["planted"] += 1
                ok = o == r["clean_text"]
                tier = "shipped" if r["tier"] == "shipped-rule" else "construction"
                tot[f"planted_{tier}"] += 1
                if ok:
                    tot["fixed"] += 1
                    tot[f"fixed_{tier}"] += 1
            elif r["kind"] == "clean":
                tot["clean_lines"] += 1
                tot["clean_changed"] += int(o != r["text"])
            else:
                tot["bait_lines"] += 1
                tot["bait_changed_exact"] += int(o != r["text"])
                tot["editorial_overreach"] += int(changed_meaning)
    metrics = {}
    if unaligned and not tot["lines"]:
        reason = "output line count differs from the fixture; no per-line comparison is sound"
        for k in ("fix_rate", "fix_rate_shipped_rule", "fix_rate_construction_only"):
            metrics[k] = None
            nulls[k] = reason
        metrics.update({"meaning_change": None, "editorial_overreach": None, "clean_changed": None})
        nulls["meaning_change"] = reason
    else:
        metrics = {
            "fix_rate": _ratio(tot["fixed"], tot["planted"], "fix_rate", "no planted defects", nulls),
            "fix_rate_shipped_rule": _ratio(tot["fixed_shipped"], tot["planted_shipped"],
                                            "fix_rate_shipped_rule", "no shipped-rule defects", nulls),
            "fix_rate_construction_only": _ratio(tot["fixed_construction"], tot["planted_construction"],
                                                 "fix_rate_construction_only", "no construction-only defects", nulls),
            "clean_changed": tot["clean_changed"],
            "bait_changed_exact": tot["bait_changed_exact"],
            "editorial_overreach": tot["editorial_overreach"],
            "meaning_change": tot["meaning_change"],
            "meaning_change_lines": meaning_lines,
        }
    return {"mode": "formatted", "manifest": {"seed": manifest.get("seed"), **manifest["counts"]},
            "unaligned": unaligned, "totals": tot, "metrics": metrics, "nulls": nulls}


# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--report")
    ap.add_argument("--formatted-en")
    ap.add_argument("--formatted-ru")
    ap.add_argument("--arm")
    a = ap.parse_args(argv)
    manifest = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    if a.formatted_en or a.formatted_ru:
        if manifest.get("kind") != "typo":
            ap.error("--formatted-* needs the typo manifest")
        outs = {}
        if a.formatted_en:
            outs["en"] = Path(a.formatted_en).read_text(encoding="utf-8")
        if a.formatted_ru:
            outs["ru"] = Path(a.formatted_ru).read_text(encoding="utf-8")
        result = score_formatted(manifest, outs)
    else:
        if not a.report:
            ap.error("--report is required unless --formatted-en/--formatted-ru is given")
        findings = find_findings(Path(a.report).read_text(encoding="utf-8"))
        result = (score_ui if manifest.get("kind") == "ui" else score_typo_review)(manifest, findings)
    result["arm"] = a.arm
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
