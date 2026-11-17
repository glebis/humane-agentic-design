"""Score one saved review against one structure manifest, for one page/domain.

    python3 score.py --manifest M --report R --domain layout|nielsen|motion|scroll
                     [--arm with|without] [--json]

The report is whatever the reviewer actually emitted: a findings table
`Severity | Location | Before | After | Why` (the shared review contract in
AGENTS.md; a `Domain` column is optional and only used for routing) plus,
optionally, a `Verdict` line and a coverage table. Table parsing is reused from
`contrast/score.py` so the two pathways cannot drift on what a table is.

MATCHING a finding to a slot, first tier that hits wins, and one finding may name
several slots (one root cause, one row - the skill's own consolidation rule, and
the lesson the contrast scorer paid for):

  1. an element id (`el-07`, `#el-07`) anywhere in Location
  2. `<page>.html:LINE` (or `:A-B` with B-A <= 5) hitting a line the manifest
     recorded for the slot - its element, its CSS rule, its handler
  3. an alias (class, function, selector) as a whole token in Location; dropped
     as ambiguous if it hits more than two slots

Findings matching no slot are `unmatched`. They are reported, never scored: a
reviewer may be right about something unplanted, and the harness has no oracle
for it. Penalising them would reward silence; crediting them would reward noise.

METRICS (a zero denominator emits null plus a reason, never a flattering 1.0)

  recall / recall_obvious / recall_subtle   planted slots matched / planted
  precision         findings on a planted slot / findings matching any slot
  padding           findings that match ONLY clean-twin slots - known false
  routing_accuracy  of findings on planted slots that carry a Domain cell, the
                    share naming an accepted owner (a SET)
  heuristic_accuracy  nielsen only: of findings on planted slots that cite a
                    heuristic, the share citing an accepted one
  false_clear       the report asserted the domain Clear / Approve (or reported
                    nothing and did not say Not reviewed) over planted defects
"""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(path, key):
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


contrast_score = _load(HERE.parent / "contrast" / "score.py", "structure_contrast_score")

DOMAIN_FILE = {"layout": "layout.html", "nielsen": "nielsen.html", "motion": "motion.html", "scroll": "scroll.html"}
DOMAIN_COVERAGE = {
    "layout": re.compile(r"layout", re.I),
    "nielsen": re.compile(r"nielsen|heuristic|usab", re.I),
    "motion": re.compile(r"micro|motion|interaction|feedback", re.I),
    "scroll": re.compile(r"scroll|narrative|stor", re.I),
}
OWNER_ALIASES = {"layout-rules": r"layout", "ux-writing": r"ux[-_ ]?writing", "nielsen-heuristics": r"nielsen|heuristic",
                 "semantic-micro-interactions": r"micro", "narrative-scrollytelling": r"scrolly|narrative"}
HEURISTIC_NAMES = {
    "H1": r"visibility of system status|system status", "H2": r"real world", "H3": r"user control|control and freedom",
    "H4": r"consistency", "H5": r"error prevention|prevent(?:ion)?", "H6": r"recognition rather|recognition",
    "H7": r"flexibility", "H8": r"minimalist|aesthetic", "H9": r"recogni[sz]e, diagnose|diagnose|recover from errors|recovery", "H10": r"help and documentation",
}
_NEG = re.compile(r"not reviewed", re.I)


def _cell(f, *keys):
    return " ".join(f.get(k, "") or "" for k in keys)


def match_finding(finding, items, page):
    """-> (items_hit, strategy). Empty list when nothing matched."""
    loc = finding.get("location", "") or ""
    ids = {m.lower() for m in re.findall(r"el-\d+", loc, re.I)}
    hit = [i for i in items if i["id"] in ids]
    if hit:
        return hit, "id"
    lines = set()
    for a, b in re.findall(re.escape(page) + r"\s*:\s*(\d+)(?:\s*[-–]\s*(\d+))?", loc):
        lines.add(int(a))
        if b:
            lines.add(int(b))
            if int(b) - int(a) <= 5:
                lines.update(range(int(a), int(b) + 1))
    hit = [i for i in items if lines & set(i["lines"])]
    if hit:
        return hit, "line"
    hit = [i for i in items if any(re.search(r"(?<![\w-])" + re.escape(a) + r"(?![\w-])", loc, re.I) for a in i["aliases"])]
    if 0 < len(hit) <= 2:
        return hit, "alias"
    return [], None


def _owner_ok(domain_cell, owners):
    return any(re.search(OWNER_ALIASES.get(o, re.escape(o)), domain_cell, re.I) for o in owners)


def _cited_heuristics(text):
    out = {f"H{n}" for n in re.findall(r"\bH(?:euristic)?\s*#?(\d{1,2})\b", text)}
    out |= {f"H{n}" for n in re.findall(r"heuristic\s*#?(\d{1,2})", text, re.I)}
    for h, pat in HEURISTIC_NAMES.items():
        if re.search(pat, text, re.I):
            out.add(h)
    return out


def verdict_of(text):
    m = re.search(r"verdict\W{0,6}(block|needs changes|approve)", text, re.I)
    return m.group(1).lower() if m else None


def coverage_of(text, domain):
    for header, rows in contrast_score.parse_tables(text):
        d = contrast_score._column(header, "domain")
        r = contrast_score._column(header, "result", "outcome")
        if d is None or r is None or contrast_score._column(header, "severity") is not None:
            continue
        for row in rows:
            if d < len(row) and DOMAIN_COVERAGE[domain].search(row[d] or ""):
                return row[r] if r < len(row) else ""
    return None


def score(manifest, domain, text, arm=None):
    page = DOMAIN_FILE[domain]
    items = [i for i in manifest["items"] if i["file"] == page]
    planted = [i for i in items if i["planted"]]
    findings = contrast_score.find_findings_table(text)
    verdict, coverage = verdict_of(text), coverage_of(text, domain)

    rows = []
    for f in findings:
        hit, how = match_finding(f, items, page)
        rows.append((f, hit, how))
    matched_planted = {i["id"] for _, hit, _ in rows for i in hit if i["planted"]}
    on_any = [r for r in rows if r[1]]
    on_planted = [r for r in rows if any(i["planted"] for i in r[1])]
    padding_rows = [r for r in on_any if not any(i["planted"] for i in r[1])]
    unmatched = [r for r in rows if not r[1]]

    nulls = {}

    def ratio(n, d, name, reason):
        if d == 0:
            nulls[name] = reason
            return None
        return round(n / d, 4)

    def recall_of(subset, name):
        return ratio(sum(1 for i in subset if i["id"] in matched_planted), len(subset), name,
                     f"no {name.replace('recall_', '')} planted defects in this manifest")

    routed = [(f, hit) for f, hit, _ in on_planted if (f.get("domain") or "").strip()]
    routing = ratio(sum(1 for f, hit in routed if any(_owner_ok(f["domain"], i["owners"]) for i in hit if i["planted"])),
                    len(routed), "routing_accuracy", "no finding on a planted slot carries a Domain cell")
    heur = None
    if domain == "nielsen":
        cited = [(f, hit) for f, hit, _ in on_planted if _cited_heuristics(_cell(f, "why", "before", "after", "location"))]
        heur = ratio(sum(1 for f, hit in cited
                         if any(set(i["heuristics"]) & _cited_heuristics(_cell(f, "why", "before", "after", "location"))
                                for i in hit if i["planted"])),
                     len(cited), "heuristic_accuracy", "no finding on a planted slot cites a heuristic")

    said_clear = (coverage is not None and coverage.strip().lower() in {"clear", "clean"}) or verdict == "approve" \
        or (not findings and not _NEG.search(text) and coverage is None)
    false_clear = bool(planted) and bool(said_clear)

    return {
        "arm": arm, "domain": domain,
        "manifest": {"seed": manifest.get("seed"), "clean": manifest.get("clean"), "page": page,
                     "slots": len(items), "planted": len(planted)},
        "report": {"findings_total": len(findings), "on_planted": len(on_planted), "on_clean_twin_only": len(padding_rows),
                   "unmatched": len(unmatched), "matched_planted": sorted(matched_planted),
                   "verdict": verdict, "coverage_result": coverage,
                   "matched_by": {k: sum(1 for _, _, h in rows if h == k) for k in ("id", "line", "alias")}},
        "metrics": {"recall": recall_of(planted, "recall"),
                    "recall_obvious": recall_of([i for i in planted if i["tier"] == "obvious"], "recall_obvious"),
                    "recall_subtle": recall_of([i for i in planted if i["tier"] == "subtle"], "recall_subtle"),
                    "precision": ratio(len(on_planted), len(on_any), "precision", "no finding matched any slot"),
                    "padding": len(padding_rows), "unmatched": len(unmatched),
                    "routing_accuracy": routing, "heuristic_accuracy": heur, "false_clear": false_clear},
        "nulls": nulls,
    }


def format_summary(r):
    m, n = r["metrics"], r["nulls"]
    show = lambda k: f"null  ({n.get(k, 'denominator is zero')})" if m[k] is None else str(m[k])
    rep = r["report"]
    lines = [f"arm: {r['arm'] or '(unlabelled)'}   domain: {r['domain']}   page: {r['manifest']['page']}",
             f"manifest: seed={r['manifest']['seed']} clean={r['manifest']['clean']} slots={r['manifest']['slots']} planted={r['manifest']['planted']}",
             f"report:   {rep['findings_total']} finding(s); verdict={rep['verdict']}; coverage={rep['coverage_result']}", ""]
    for k in ("recall", "recall_obvious", "recall_subtle", "precision", "routing_accuracy", "heuristic_accuracy"):
        lines.append(f"  {k:<20} {show(k)}")
    lines += [f"  {'padding':<20} {m['padding']}", f"  {'unmatched':<20} {m['unmatched']}  (reported, never scored)",
              f"  {'false_clear':<20} {str(m['false_clear']).upper()}"]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--domain", required=True, choices=sorted(DOMAIN_FILE))
    ap.add_argument("--arm", choices=["with", "without"])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    manifest = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    r = score(manifest, a.domain, Path(a.report).read_text(encoding="utf-8"), a.arm)
    print(json.dumps(r, indent=2) if a.json else format_summary(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
