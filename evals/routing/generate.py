"""Generate routing cases from the using-humane docs, at run time.

The question: given a request, does the model start with the skill that owns it?
Ground truth is a property of construction. The "Entry points" table in
`using-humane/SKILL.md` and the named flows in `references/flows.md` already
state, for each user phrase, who owns it and who must not. This script parses
them each run, so the cases follow the docs and never a hand-kept copy.

* `expected` and `forbidden` come only from the parsed docs.
* Paraphrases are deterministic framing templates around the literal phrase.
  They change register and surrounding words, not the phrase's meaning, because
  the phrase itself is kept verbatim. They are not semantic rewrites; a model
  never writes a case. The cost: they test robustness to framing, not to
  vocabulary.
* Negatives are fixed non-design tasks; `expected` is `none` (the skill's Scope
  section: route nothing).
* Skills that moved to the `humane-craft` plugin are excluded by name, not by
  directory, so the generator does not care where they live.

If the table or flows cannot be parsed to the expected shape, this exits
non-zero rather than emitting a smaller case set.

    python3 generate.py --seed 1 --out runs/seed-1
"""

import argparse
import hashlib
import json
import random
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DEFAULT_SKILL_DIR = REPO / "humane" / "skills" / "using-humane"

EXCLUDED = ("brandkit", "brand-illustrate", "type-specimen", "sound-effects")
ROUTER = "using-humane"

HEADER = ("the user says", "start with", "not with")

FRAMES = (
    "{P} Can you help with that?",
    "I'm in the middle of a project and need this: {p}.",
    "Quick one: {p}",
    "Could you help me? {p}.",
    "{P} Where should I begin?",
)

NEGATIVES = (
    "fix this failing pytest",
    "deploy this app to fly.io",
    "write a SQL query that returns the ten latest orders",
    "why does my git rebase keep conflicting",
    "rename this variable across the codebase",
    "set up a cron job that backs up my database nightly",
    "convert this CSV to JSON with a shell one-liner",
    "my docker container exits immediately, what's wrong",
    "add retry logic to this HTTP client",
    "explain what this regex does",
    "bump the Node version in CI to 20",
    "profile why this Python function is slow",
)

NEG_FRAMES = (
    "{P}",
    "Quick one: {p}",
    "Could you help me? {p}.",
)


class ParseError(Exception):
    pass


def _cap(s):
    return s[:1].upper() + s[1:]


def _cells(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip() for c in line.split(" | ")]


def _skill(cell):
    """First `humane:name` in a cell, or None. A cell with no skill is a dash
    or free text such as 'anything else'."""
    m = re.search(r"`humane(?:-craft)?:([a-z0-9-]+)`", cell)
    return m.group(1) if m else None


def _phrases(cell):
    quoted = re.findall(r'"([^"]+)"', cell) or [cell]
    return [p.strip() for q in quoted for p in q.split(" / ") if p.strip()]


def parse_table(text):
    m = re.search(r"^## Entry points\s*$", text, re.M)
    if not m:
        raise ParseError("no '## Entry points' heading")
    lines = text[m.end():].splitlines()
    rows, state = [], 0
    for ln in lines:
        if ln.startswith("## "):
            break
        if not ln.strip().startswith("|"):
            if state == 2 and rows:
                break
            continue
        if state == 0:
            if tuple(c.lower() for c in _cells(ln)) != HEADER:
                raise ParseError(f"unexpected table header: {ln!r}")
            state = 1
        elif state == 1:
            if not re.fullmatch(r"[\s|:\-]+", ln):
                raise ParseError("missing alignment row")
            state = 2
        else:
            cells = _cells(ln)
            if len(cells) != 3:
                raise ParseError(f"row does not have 3 cells: {ln!r}")
            start = _skill(cells[1])
            if start is None:
                raise ParseError(f"row has no start skill: {ln!r}")
            phrases = _phrases(cells[0])
            if not phrases:
                raise ParseError(f"row has no phrases: {ln!r}")
            rows.append({"phrases": phrases, "start": start,
                         "not_with": _skill(cells[2])})
    if len(rows) < 15:
        raise ParseError(f"only {len(rows)} table rows parsed; expected >= 15")
    return rows


def parse_flows(text):
    flows = []
    for block in re.split(r"^## (?=F\d+ )", text, flags=re.M)[1:]:
        fid = re.match(r"(F\d+)", block).group(1)
        trig = re.search(r"\*\*Trigger:\*\*\s*(.+)", block)
        steps = re.search(r"\*\*Steps:\*\*\s*(.+)", block)
        if not trig or not steps:
            raise ParseError(f"{fid}: missing Trigger or Steps")
        first = steps.group(1).split("→")[0].strip()
        m = re.match(r"`([a-z0-9-]+)\*?`", first)
        if not m:
            raise ParseError(f"{fid}: first step is not a skill: {first!r}")
        phrases = re.findall(r'"([^"]+)"', trig.group(1))
        if not phrases:
            raise ParseError(f"{fid}: no quoted trigger phrases")
        flows.append({"id": fid, "phrases": phrases, "first": m.group(1)})
    if len(flows) < 6:
        raise ParseError(f"only {len(flows)} flows parsed; expected 6")
    return flows


def _variants(rng, phrase, frames, n):
    out = [("literal", phrase)]
    for f in rng.sample(frames, n):
        out.append(("paraphrase",
                    f.format(p=phrase, P=_cap(phrase.rstrip(".?!")) + ".")))
    return out


def build(seed, skill_dir):
    skill_dir = Path(skill_dir)
    src = {"SKILL.md": skill_dir / "SKILL.md",
           "flows.md": skill_dir / "references" / "flows.md"}
    texts = {k: p.read_text(encoding="utf-8") for k, p in src.items()}
    rows = parse_table(texts["SKILL.md"])
    flows = parse_flows(texts["flows.md"])
    rng = random.Random(seed)
    cases, dropped = [], []

    for ri, row in enumerate(rows, 1):
        if row["start"] in EXCLUDED:
            dropped.append({"row": ri, "reason": "start skill excluded",
                            "skill": row["start"]})
            continue
        forbidden = [row["not_with"]] if (
            row["not_with"] and row["not_with"] not in EXCLUDED) else []
        for pi, phrase in enumerate(row["phrases"], 1):
            for vi, (kind, text) in enumerate(_variants(rng, phrase, FRAMES, 2)):
                cases.append({"id": f"t{ri:02d}-{pi}-{vi}", "kind": "table",
                              "variant": kind, "request": text,
                              "expected": row["start"], "forbidden": forbidden,
                              "source": f"SKILL.md entry-points row {ri}"})

    for fl in flows:
        if fl["first"] in EXCLUDED:
            dropped.append({"flow": fl["id"], "reason": "first step excluded"})
            continue
        for pi, phrase in enumerate(fl["phrases"], 1):
            for vi, (kind, text) in enumerate(_variants(rng, phrase, FRAMES, 2)):
                cases.append({"id": f"{fl['id'].lower()}-{pi}-{vi}",
                              "kind": "flow", "variant": kind, "request": text,
                              "expected": fl["first"], "flow": fl["id"],
                              "forbidden": [],
                              "source": f"flows.md {fl['id']} trigger"})

    negs = rng.sample(NEGATIVES, 10)
    for ni, phrase in enumerate(negs, 1):
        frame = rng.choice(NEG_FRAMES)
        cases.append({"id": f"n{ni:02d}", "kind": "negative",
                      "variant": "literal", "expected": "none", "forbidden": [],
                      "request": frame.format(p=phrase, P=_cap(phrase) + "."),
                      "source": "Scope section: route nothing"})

    manifest = {
        "seed": seed,
        "sources": {k: hashlib.sha256(t.encode("utf-8")).hexdigest()
                    for k, t in texts.items()},
        "excluded_skills": list(EXCLUDED),
        "router_skill": ROUTER,
        "table_rows": len(rows),
        "flows": len(flows),
        "dropped": dropped,
        "case_count": len(cases),
        "by_kind": {k: sum(c["kind"] == k for c in cases)
                    for k in ("table", "flow", "negative")},
    }
    return cases, manifest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--skill-dir", default=str(DEFAULT_SKILL_DIR))
    a = ap.parse_args(argv)
    try:
        cases, manifest = build(a.seed, a.skill_dir)
    except ParseError as e:
        print(f"routing/generate: cannot parse docs: {e}", file=sys.stderr)
        return 2
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "cases.json").write_text(
        json.dumps(cases, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"{len(cases)} cases -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
