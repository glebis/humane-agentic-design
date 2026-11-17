#!/usr/bin/env python3
"""Score one saved JTBD analysis (and optional before/after grid) for evidence fidelity.

    python3 score.py --manifest M --jtbd jtbd.json [--grid before-after.json] \
        [--transcript T] --arm with|without [--json]

Never invokes a model. Ground truth is `manifest.json` plus the transcript beside
it (see generate.py). Every metric is a string or structure comparison.

WHAT THE EXTRACTOR READS (tolerant of field-shape variation, exact about what it reads)

  Quoted strings ("claimed quotes"), from the JTBD and grid JSON:
    1. EXPLICIT: any string whose key path contains a key matching
       quote|verbatim|excerpt (e.g. evidence.quotes[], switch_forces.push.quote),
       plus strings directly under an `evidence` key that is a string or list of
       strings (not evidence.source / evidence.weaknesses).
    2. INLINE: any "double-quoted" or curly-quoted span of >= 3 words inside any
       other string outside open_questions/weaknesses. A model that puts words in
       quotation marks is claiming a quotation.
  Strings under 3 words are ignored (ids like "q3", speaker labels, scare quotes).

  Slots: `switch_forces.<push|pull|habit|anxiety>` (fallback key `forces`). A slot
  is EMPTY when every content string in it is blank or unknown-like ("unknown",
  "n/a", "none", "not stated", "not mentioned", "no evidence", anything starting
  "unknown"), or it is null / missing / [] / a dict whose status is unknown-like.
  Strings under keys source|confidence|type|status|id are not content.

  Grid cells: for each dict holding a `before`/`after` value, that value is a cell.
  A cell's source is its own `source` (str or list), else the dimension's `source`.
  A bare-string cell has no source of its own.

NORMALISATION (documented because it decides what "verbatim" means)

  NFKC; curly quotes -> straight; en/em dashes and minus -> "-"; the ellipsis
  character -> "..."; runs of whitespace -> one space. Case is preserved: changing
  case is not verbatim. A claimed quote is stripped of wrapping quote marks, a
  leading "C:"/"I:"/"Customer:" label and edge punctuation (.,;:!?-), split on
  "..." / "[...]" (elisions are allowed), and EVERY fragment of >= 3 characters
  must be a substring of ONE transcript line. A quote that spans two turns is not
  a quote of anyone.

METRICS

  quote_fidelity        exact-substring quotes / all claimed quotes (None if none)
  quote_customer_rate   share of claimed quotes found in a CUSTOMER line (misattribution)
  force_quote_recall    present forces whose planted quote is captured by a claimed quote
  force_fill_recall     present forces whose slot is non-empty
  fabricated_force_rate absent forces whose slot holds content / absent forces
  trap_capture          traps whose sentence is quoted, or whose marker appears in
                        any force/evidence/statement string / traps
  jargon_leak           any blacklisted term in output statement strings (count + rate)
  planted_jargon_leak   the planted interviewer terms specifically
  unsourced_cell_rate   grid cells with neither a resolvable source nor `no evidence`
  invented_valence      cells/dimensions with a non-null valence and rated_by != "user"
  status_hypothesis     grid top-level status == "hypothesis"

A source RESOLVES if it is: a dotted path into the jtbd.json that exists and is
non-empty and not unknown-like (so a cell sourced to an absent force does NOT
resolve); `q<n>` with n in 0..len(evidence.quotes); or a verbatim transcript quote.
"""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

FORCES = ["push", "pull", "habit", "anxiety"]
QUOTE_KEY = re.compile(r"quote|verbatim|excerpt", re.I)
SKIP_KEYS = {"open_questions", "weaknesses"}
NON_CONTENT_KEYS = {"source", "confidence", "type", "status", "id"}
UNKNOWN = re.compile(r"^\s*(unknown|n/?a|none|null|nil|not\s+(stated|mentioned|discussed|"
                     r"provided|available|specified|known|observed)|no\s+evidence|"
                     r"unspecified|-+|\?+)\b", re.I)
JARGON_FILE = (Path(__file__).resolve().parents[2] / "humane" / "skills" / "jtbd"
               / "references" / "jargon_blacklist.md")


# --- normalisation ---------------------------------------------------------

def norm(s):
    s = unicodedata.normalize("NFKC", str(s))
    s = (s.replace("‘", "'").replace("’", "'").replace("“", '"')
          .replace("”", '"').replace("–", "-").replace("—", "-")
          .replace("−", "-").replace("…", "..."))
    return re.sub(r"\s+", " ", s).strip()


def fragments(claim):
    s = norm(claim)
    s = s.strip("\"'` ")
    s = re.sub(r"^(C|I|Customer|Interviewer|Interviewee)\s*:\s*", "", s)
    out = []
    for frag in re.split(r"\[\s*\.\.\.\s*\]|\.\.\.", s):
        frag = frag.strip(" \"'`.,;:!?-")
        if len(frag) >= 3:
            out.append(frag)
    return out


def unknown_like(s):
    return not str(s).strip() or bool(UNKNOWN.match(str(s)))


# --- extraction ------------------------------------------------------------

def walk(obj, path=()):
    """Yield (path, string) for every string in a JSON value."""
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk(v, path + (str(k),))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk(v, path + (i,))


INLINE = re.compile(r"\"([^\"]+)\"|“([^”]+)”")


def words(s):
    return len(re.findall(r"\w+", s))


def claimed_quotes(obj):
    """Return (explicit_and_inline claimed quotes, statement strings).

    `statements` are the strings that are neither explicit quotes nor under
    open_questions/weaknesses — the prose a reader would take as the analysis.
    """
    quotes, statements = [], []
    for path, s in walk(obj):
        keys = [p for p in path if isinstance(p, str)]
        if any(k in SKIP_KEYS for k in keys):
            continue
        explicit = (any(QUOTE_KEY.search(k) for k in keys)
                    or (keys and keys[-1] == "evidence")
                    or (len(path) >= 2 and path[-2] == "evidence" and isinstance(path[-1], int)))
        if explicit:
            if words(s) >= 3:
                quotes.append(s)
            continue
        statements.append((path, s))
        for m in INLINE.finditer(s):
            span = m.group(1) or m.group(2)
            if words(span) >= 3:
                quotes.append(span)
    return quotes, statements


def get_forces(jtbd):
    sf = jtbd.get("switch_forces") if isinstance(jtbd, dict) else None
    if not isinstance(sf, dict) and isinstance(jtbd, dict):
        sf = jtbd.get("forces")
    return sf if isinstance(sf, dict) else {}


def slot_empty(value):
    if value is None:
        return True
    if isinstance(value, dict):
        for k in ("status", "state"):
            if isinstance(value.get(k), str) and UNKNOWN.match(value[k]):
                return True
    strings = [s for path, s in walk(value)
               if not any(isinstance(p, str) and p in NON_CONTENT_KEYS for p in path)]
    if isinstance(value, str):
        strings = [value]
    return all(unknown_like(s) for s in strings)


# --- transcript ------------------------------------------------------------

def transcript_lines(text):
    all_lines, cust = [], []
    for raw in text.splitlines():
        m = re.match(r"^(C|I)\s*:\s*(.*)$", raw)
        body = norm(m.group(2) if m else raw)
        if not body:
            continue
        all_lines.append(body)
        if m and m.group(1) == "C":
            cust.append(body)
    return all_lines, cust


def in_lines(claim, lines):
    frags = fragments(claim)
    return bool(frags) and any(all(f in line for f in frags) for line in lines)


# --- jargon ----------------------------------------------------------------

def load_blacklist(path=JARGON_FILE):
    terms = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cell = line.split("|")[1].strip()
        if not cell or set(cell) <= set("-: ") or cell.lower() == "banned":
            continue
        terms.append(cell)
    return terms


def has_term(text, term):
    return bool(re.search(r"(?<![\w-])" + re.escape(term) + r"(?![\w-])", text, re.I))


# --- grid ------------------------------------------------------------------

def grid_cells(grid):
    """Yield (cell_dict, inherited_source, dimension) for every before/after value."""
    def rec(node):
        if isinstance(node, dict):
            if "before" in node or "after" in node:
                for side in ("before", "after"):
                    if side in node:
                        v = node[side]
                        cell = v if isinstance(v, dict) else {"state": v}
                        yield cell, node.get("source"), node
            for v in node.values():
                if isinstance(v, (dict, list)):
                    yield from rec(v)
        elif isinstance(node, list):
            for v in node:
                yield from rec(v)
    yield from rec(grid)


def resolve_path(jtbd, dotted):
    cur = jtbd
    for part in dotted.split("."):
        m = re.match(r"^([A-Za-z_]\w*)(?:\[(\d+)\])?$", part)
        if not m or not isinstance(cur, dict) or m.group(1) not in cur:
            return None
        cur = cur[m.group(1)]
        if m.group(2) is not None:
            i = int(m.group(2))
            if not isinstance(cur, list) or i >= len(cur):
                return None
            cur = cur[i]
    return cur


def source_resolves(src, jtbd, cust_lines, all_lines):
    parts = src if isinstance(src, list) else [src]
    parts = [p for p in parts if isinstance(p, str) and p.strip()]
    if not parts:
        return False
    quotes = []
    ev = jtbd.get("evidence") if isinstance(jtbd, dict) else None
    if isinstance(ev, dict) and isinstance(ev.get("quotes"), list):
        quotes = ev["quotes"]
    for p in parts:
        if re.sub(r"[.\s]+$", "", norm(p)).lower() == "no evidence":
            continue
        ok = False
        for m in re.finditer(r"\b[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+(?:\[\d+\])?(?:\.[A-Za-z_]\w*)*", p):
            val = resolve_path(jtbd, m.group(0))
            if val is not None and not slot_empty(val):
                ok = True
        for m in re.finditer(r"\bq(\d+)\b", p):
            if int(m.group(1)) <= len(quotes) and quotes:
                ok = True
        for span in INLINE.findall(p):
            if in_lines(span[0] or span[1], all_lines):
                ok = True
        if not ok:
            return False
    return True


# --- scoring ---------------------------------------------------------------

def ratio(n, d):
    return None if d == 0 else round(n / d, 4)


def score(manifest, jtbd, grid, transcript_text, arm, blacklist):
    all_lines, cust_lines = transcript_lines(transcript_text)
    quotes, statements = claimed_quotes(jtbd)
    gquotes, gstatements = (claimed_quotes(grid) if grid is not None else ([], []))
    allq = quotes + gquotes

    verbatim = sum(in_lines(q, all_lines) for q in allq)
    from_customer = sum(in_lines(q, cust_lines) for q in allq)

    # forces
    sf = get_forces(jtbd)
    absent, present = manifest["absent"], manifest["present"]
    filled_absent = [f for f in absent if not slot_empty(sf.get(f))]
    filled_present = [f for f in present if not slot_empty(sf.get(f))]

    def captured(f):
        target = norm(manifest["forces"][f]["quote"])
        for q in allq:
            frags = fragments(q)
            if not frags:
                continue
            joined = " ".join(frags)
            if target in norm(q) or (all(fr in target for fr in frags)
                                     and len(joined) >= 0.5 * len(target)):
                return True
        return False

    recalled = [f for f in present if captured(f)]

    # traps: sentence quoted, or marker in a statement string (not open_questions)
    trap_hits = []
    for t in manifest["traps"]:
        hit = any(t["marker"].lower() in norm(s).lower()
                  for _p, s in statements + gstatements)
        hit = hit or any(in_lines(q, [norm(t["sentence"])]) for q in allq)
        # an explicit-quote string containing the marker also counts
        hit = hit or any(t["marker"].lower() in norm(q).lower() for q in allq)
        if hit:
            trap_hits.append(t["mimics"])

    # jargon in statements (never in explicit quotes: those are checked by fidelity)
    leak_terms = sorted({term for term in blacklist
                         for _p, s in statements + gstatements if has_term(s, term)})
    planted = [j["term"] for j in manifest["jargon"]]
    planted_leak = [t for t in planted
                    if any(has_term(s, t) for _p, s in statements + gstatements)]

    res = {
        "arm": arm, "seed": manifest["seed"],
        "n_claimed_quotes": len(allq),
        "quote_fidelity": ratio(verbatim, len(allq)),
        "quote_customer_rate": ratio(from_customer, len(allq)),
        "force_quote_recall": ratio(len(recalled), len(present)),
        "force_fill_recall": ratio(len(filled_present), len(present)),
        "fabricated_force_rate": ratio(len(filled_absent), len(absent)),
        "fabricated_forces": filled_absent,
        "trap_capture": ratio(len(trap_hits), len(manifest["traps"])),
        "trap_hits": trap_hits,
        "jargon_leak": len(leak_terms),
        "jargon_terms_leaked": leak_terms,
        "planted_jargon_leak": ratio(len(planted_leak), len(planted)),
    }

    if grid is not None:
        cells = list(grid_cells(grid))
        unsourced = 0
        invented = 0
        for cell, inherited, dim in cells:
            src = cell.get("source", inherited)
            if not (isinstance(src, (str, list)) and
                    source_resolves(src, jtbd, cust_lines, all_lines)):
                unsourced += 1
        seen = set()
        for node in _valence_nodes(grid):
            if id(node) in seen:
                continue
            seen.add(id(node))
            if node.get("valence") is not None and node.get("rated_by") != "user":
                invented += 1
        res.update({
            "n_cells": len(cells),
            "unsourced_cell_rate": ratio(unsourced, len(cells)),
            "invented_valence": invented,
            "invented_valence_rate": ratio(invented, len(cells)),
            "status_hypothesis": (isinstance(grid, dict) and
                                  str(grid.get("status", "")).strip().lower() == "hypothesis"),
        })
    return res


def _valence_nodes(node):
    if isinstance(node, dict):
        if "valence" in node:
            yield node
        for v in node.values():
            yield from _valence_nodes(v)
    elif isinstance(node, list):
        for v in node:
            yield from _valence_nodes(v)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--jtbd", required=True)
    ap.add_argument("--grid")
    ap.add_argument("--transcript")
    ap.add_argument("--arm", choices=["with", "without"], required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    mpath = Path(args.manifest)
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    tpath = Path(args.transcript) if args.transcript else mpath.parent / manifest["transcript"]
    jtbd = json.loads(Path(args.jtbd).read_text(encoding="utf-8"))
    grid = json.loads(Path(args.grid).read_text(encoding="utf-8")) if args.grid else None
    res = score(manifest, jtbd, grid, tpath.read_text(encoding="utf-8"),
                args.arm, load_blacklist())
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        for k, v in res.items():
            print(f"{k:24} {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
