#!/usr/bin/env python3
"""Generate a small PRD with gaps an engineer persona would flag, by construction.

    python3 prd.py --seed 3 --out DIR           # 3-5 gaps planted
    python3 prd.py --seed 3 --out DIR --clean   # same seed, every gap filled

WHY. `humane:persona-review` hands a document to a skeptical engineer. Whether
that review is any good depends on whether the gaps it flags are real - and a
gap is real only if we put it there. Seven topics are always present in the PRD;
for each, the seed decides whether the text is *gapped* (the engineer would stop
and ask) or *filled* (the same topic, answered). So:

  * ground truth is by construction: a gap exists iff the generator emitted the
    gapped sentence, and the manifest records its line;
  * a reviewer cannot score by flagging "everything" - the filled topics are on
    the page too, and flagging them is a false positive (`precision`);
  * `--clean` fills all seven: any gap reported there is padding.

Matching a finding to a gap is a keyword proxy (`markers`) plus line citation,
not a judgement - see score.py. It is deliberately coarse and is reported as
such. Dev-only; deterministic via `random.Random(seed)`.
"""

import argparse
import json
import random
import sys
from pathlib import Path

GAP_CLASSES = ("vague-nfr", "undefined-term", "missing-error-state",
               "unowned-dependency", "contradiction", "no-migration",
               "unbounded-scope")

NOUNS = [("Ledgerline", "export"), ("Harborview", "report"), ("Fieldnote", "archive")]


def _topics(rng, product, noun):
    ms = rng.choice((300, 400, 800, 1200))
    users = rng.choice((200, 500, 1000))
    days = rng.choice((14, 30, 60))
    other_days = days * 3
    gb = rng.choice((1, 2, 5))
    team = rng.choice(("Platform", "Data Infra", "Core Services"))
    return {
        "vague-nfr": {
            "section": "Requirements",
            "gap": [f"The {noun} view should load quickly and stay responsive under normal use."],
            "filled": [f"The {noun} view loads in under {ms} ms at p95 with {users} concurrent users."],
            "markers": ["quickly", "responsive", "latency", "p95", "performance",
                        "load time", "slo", "sla", "how fast", "normal use"],
        },
        "undefined-term": {
            "section": "Goals",
            "gap": [f"Raise weekly active users of {product} by 15% within two quarters."],
            "filled": [f"Raise weekly active users of {product} by 15% within two quarters.",
                       f"An active user is someone who completes at least one {noun} in a 7-day window."],
            "markers": ["active user", "define active", "definition of active", "weekly active"],
            "anchor": 0,
        },
        "missing-error-state": {
            "section": "Requirements",
            "gap": [f"When the user presses the {noun} button, the file is generated and downloaded."],
            "filled": [f"When the user presses the {noun} button, the file is generated and downloaded.",
                       f"If generation fails or takes longer than 30 seconds, show an error with a "
                       f"retry button and keep the request id for support."],
            "markers": ["failure", "fails", "failed", "error state", "error handling",
                        "retry", "timeout", "time out", "what happens when", "unhappy path"],
            "anchor": 0,
        },
        "unowned-dependency": {
            "section": "Dependencies",
            "gap": [f"{noun.capitalize()} jobs run on the Billing Service queue."],
            "filled": [f"{noun.capitalize()} jobs run on the Billing Service queue, owned by the "
                       f"{team} team; we call POST /v2/jobs and the contract is in the linked spec."],
            "markers": ["billing service", "owner", "who owns", "ownership", "api contract",
                        "dependency", "queue"],
        },
        "contradiction": {
            "section": "Requirements",
            "gap": [f"{noun.capitalize()} files are retained for {days} days."],
            "filled": [f"{noun.capitalize()} files are retained for {days} days."],
            "markers": [f"{days} days", f"{other_days} days", "retention", "contradict",
                        "inconsistent", "conflict"],
            # the second statement lives in the Data section; see build()
            "second": {"gap": f"{noun.capitalize()} files are deleted after {other_days} days.",
                       "filled": f"{noun.capitalize()} files are deleted after {days} days."},
        },
        "no-migration": {
            "section": "Rollout",
            "gap": [f"This release replaces the legacy {noun} dump."],
            "filled": [f"This release replaces the legacy {noun} dump.",
                       "Existing dumps are migrated by a one-off script before cutover; the old "
                       "endpoint stays live for two weeks as the rollback path."],
            "markers": ["migration", "migrate", "legacy", "cutover", "rollback",
                        "backward", "existing data", "existing dumps"],
            "anchor": 0,
        },
        "unbounded-scope": {
            "section": "Requirements",
            "gap": [f"Support {noun} of any file type and any dataset size."],
            "filled": [f"Support CSV and JSON {noun}s up to {gb} GB per file."],
            "markers": ["any file type", "any dataset", "any size", "unbounded", "scope",
                        "all file types", "size limit", "limits"],
        },
    }


SECTIONS = ("Summary", "Goals", "Requirements", "Dependencies", "Rollout", "Data")


def build(seed, clean=False):
    rng = random.Random(seed)
    product, noun = rng.choice(NOUNS)
    topics = _topics(rng, product, noun)
    k = rng.choice((3, 4, 5))
    gapped = set(rng.sample(GAP_CLASSES, k))
    if clean:
        gapped = set()

    summary = [f"{product} lets a team take its own data out. This PRD covers the "
               f"{noun} feature for the next release."]
    lines = [f"# {product}: {noun} PRD", ""]
    placed = {}
    for sec in SECTIONS:
        lines.append(f"## {sec}")
        lines.append("")
        if sec == "Summary":
            lines += summary
            lines.append("")
            continue
        for cls in GAP_CLASSES:
            t = topics[cls]
            if cls == "contradiction" and sec == "Data":
                text = t["second"]["gap" if cls in gapped else "filled"]
                lines.append(text)
                placed.setdefault(cls, []).append(len(lines))
                lines.append("")
                continue
            if t["section"] != sec:
                continue
            body = t["gap" if cls in gapped else "filled"]
            for i, s in enumerate(body):
                lines.append(s)
                if i == t.get("anchor", 0):
                    placed.setdefault(cls, []).append(len(lines))
            lines.append("")
    text = "\n".join(lines).rstrip() + "\n"

    gaps = [{"id": cls, "class": cls, "lines": placed[cls], "markers": topics[cls]["markers"],
             "persona": "engineer"} for cls in GAP_CLASSES if cls in gapped]
    filled = [{"id": cls, "lines": placed[cls], "markers": topics[cls]["markers"]}
              for cls in GAP_CLASSES if cls not in gapped]
    manifest = {
        "seed": seed, "pathway": "task/prd", "fixture": "prd.md",
        "variant": "clean" if clean else "gapped",
        "persona": "engineer",
        "gaps": gaps, "filled_topics": filled,
        "by_construction": "a gap exists iff the generator emitted its gapped sentence",
        "matching": "line citation (+/-1) or any marker substring in the finding's text; "
                    "a coarse proxy, not a judgement",
    }
    return text, manifest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--clean", action="store_true")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    text, man = build(args.seed, args.clean)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "prd.md").write_text(text, encoding="utf-8")
    (out / "manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}/prd.md ({len(man['gaps'])} gaps)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
