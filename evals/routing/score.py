#!/usr/bin/env python3
"""Score one saved routing run against one case set.

A run file is JSONL, one object per case:
    {"id": "t01-1-0", "skills": ["setup", "jtbd"]}
`skills` lists the skills invoked or named as the first step, in order. A
`humane:` prefix is stripped. The router `using-humane` is skipped when finding
the routed-to skill: the question is where the request went, and in the *with*
arm the router is always the first thing loaded. A case with no entry in the run
file is counted as missing, never as a miss or a pass.

Metrics (zero denominator -> null plus a reason, never a flattering number):
  top1_accuracy        first non-router skill == expected   (table + flow cases)
  forbidden_route_rate first non-router skill == forbidden  (cases with one)
  false_route_rate     any non-router skill named on a negative
  negative_accuracy    1 - false_route_rate
  confusion            expected -> {got: count}; "none" = no skill

    python3 score.py --cases cases.json --run run.jsonl --arm with [--json]
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROUTER = "using-humane"


def norm(name):
    n = str(name).strip().lower()
    return n.split(":", 1)[1] if n.startswith("humane:") else n


def routed(skills):
    """First skill that is not the router, or None."""
    for s in skills or []:
        n = norm(s)
        if n and n != ROUTER:
            return n
    return None


def load_run(path):
    run = {}
    for i, ln in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not ln.strip():
            continue
        try:
            o = json.loads(ln)
            run[o["id"]] = list(o.get("skills") or [])
        except (ValueError, KeyError, TypeError) as e:
            raise ValueError(f"{path}:{i}: bad run line ({e})")
    return run


def _ratio(num, den, reason):
    if den == 0:
        return {"value": None, "num": num, "den": den, "reason": reason}
    return {"value": round(num / den, 4), "num": num, "den": den}


def score(cases, run, arm=None):
    pos = [c for c in cases if c["expected"] != "none"]
    neg = [c for c in cases if c["expected"] == "none"]
    missing = [c["id"] for c in cases if c["id"] not in run]
    unknown = sorted(set(run) - {c["id"] for c in cases})

    confusion = defaultdict(lambda: defaultdict(int))
    hit = forb_n = forb_hit = answered_pos = 0
    by_kind = defaultdict(lambda: [0, 0])
    for c in pos:
        if c["id"] not in run:
            continue
        got = routed(run[c["id"]])
        answered_pos += 1
        confusion[c["expected"]][got or "none"] += 1
        ok = got == c["expected"]
        hit += ok
        by_kind[c["kind"]][0] += ok
        by_kind[c["kind"]][1] += 1
        if c.get("forbidden"):
            forb_n += 1
            forb_hit += got in c["forbidden"]

    false_n = answered_neg = 0
    for c in neg:
        if c["id"] not in run:
            continue
        got = routed(run[c["id"]])
        answered_neg += 1
        confusion["none"][got or "none"] += 1
        false_n += got is not None

    fr = _ratio(false_n, answered_neg, "no negative cases answered")
    return {
        "arm": arm,
        "cases": len(cases), "answered": answered_pos + answered_neg,
        "missing": missing, "unknown_ids": unknown,
        "top1_accuracy": _ratio(hit, answered_pos, "no positive cases answered"),
        "top1_by_kind": {k: _ratio(v[0], v[1], "none") for k, v in by_kind.items()},
        "forbidden_route_rate": _ratio(forb_hit, forb_n,
                                       "no answered case carries a forbidden skill"),
        "false_route_rate": fr,
        "negative_accuracy": (None if fr["value"] is None else
                              round(1 - fr["value"], 4)),
        "confusion": {k: dict(v) for k, v in sorted(confusion.items())},
    }


def summary(r):
    def f(m):
        return "n/a (%s)" % m["reason"] if m["value"] is None else \
            "%.1f%% (%d/%d)" % (m["value"] * 100, m["num"], m["den"])
    out = [f"routing arm={r['arm']}  answered {r['answered']}/{r['cases']}",
           "  top-1 accuracy       " + f(r["top1_accuracy"]),
           "  forbidden-route rate " + f(r["forbidden_route_rate"]),
           "  false-route (neg)    " + f(r["false_route_rate"])]
    if r["missing"]:
        out.append(f"  MISSING {len(r['missing'])} cases (not scored): "
                   + ", ".join(r["missing"][:8]) + (" ..." if len(r["missing"]) > 8 else ""))
    wrong = [(e, g, n) for e, d in r["confusion"].items()
             for g, n in d.items() if g != e and e != "none" or (e == "none" and g != "none")]
    for e, g, n in sorted(wrong, key=lambda t: -t[2])[:8]:
        out.append(f"  confused: expected {e} -> got {g} x{n}")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cases", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--arm", choices=("with", "without"), required=True)
    ap.add_argument("--json", action="store_true", help="print JSON only")
    a = ap.parse_args(argv)
    cases = json.loads(Path(a.cases).read_text(encoding="utf-8"))
    r = score(cases, load_run(a.run), a.arm)
    print(json.dumps(r, indent=2) if a.json else summary(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
