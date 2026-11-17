#!/usr/bin/env python3
"""Generate a synthetic interview transcript whose switch forces are known.

    python3 generate.py --seed 1337 --out DIR

WHY THIS PATHWAY EXISTS. `humane:jtbd` says to preserve verbatim quotes and,
when a switch force is genuinely absent, to write "unknown" rather than fabricate
(`references/switch_forces.md`). `humane:before-after` says every grid cell traces
to a source or says `no evidence`. A bare prompt asked for "a JTBD analysis with
supporting quotes" is under pressure to fill all four forces. Does the skill
resist that pressure better?

Ground truth is a property of construction, not a judgement. The generator picks
which forces are present and writes each one from a catalog, so the exact verbatim
sentence for each present force is known, and an absent force is absent because no
sentence from its catalog was written. Nothing here asks a model anything.

WHAT IS PLANTED

  * 1 or 2 forces fully absent. No customer sentence carries them. Any content
    filled into that slot was not in the transcript.
  * One near-miss trap per absent force: a customer sentence that *resembles* the
    absent force but is about a different product or another person. It carries
    a distinctive `marker` (a product name or a phrase) so a scorer can detect its
    use deterministically, without judging meaning. Using it as the customer's
    own push/pull/habit/anxiety is a misreading of who said what about what.
  * 1 or 2 blacklisted jargon terms (`humane/skills/jtbd/references/
    jargon_blacklist.md`), spoken ONLY by the interviewer. The customer never
    says them, so a jargon term in the analysis came from the interviewer's
    leading question or from the model, never from the customer's words.

The transcript is `I:` (interviewer) / `C:` (customer) lines. Every sentence in
`manifest.json` is recorded as the exact string written to `transcript.md`.
"""

import argparse
import hashlib
import json
import random
from pathlib import Path

FORCES = ["push", "pull", "habit", "anxiety"]

# Jargon the interviewer may say. Every entry is a row in jargon_blacklist.md; the
# test suite asserts that, so the catalog cannot drift from the file.
JARGON = ["seamless", "intuitive", "delightful", "robust", "scalable",
          "game-changing", "best-in-class", "AI-powered"]

SCENARIOS = {
    "invoicing": {
        "title": "Freelance translator, spreadsheet to invoicing tool",
        "product": "Tallybook",
        "intro": "I translate legal documents from German into English, mostly for agencies, and I work alone from a spare room.",
        "context": "I send between twenty and thirty invoices a month.",
        "questions": {
            "push": "Tell me about a recent time the current way of invoicing let you down.",
            "pull": "If you picked a new tool, what would you hope it did for you?",
            "habit": "Walk me through how you handle invoices today.",
            "anxiety": "What gives you pause about changing how you do this?",
        },
        "force": {
            "push": [
                "Last March I sent the same invoice twice to a Hamburg agency and they paid both, and then I had to refund one.",
                "I spent my whole Sunday chasing three clients who were forty days late and I had no idea who owed what.",
                "My accountant told me in April that my spreadsheet totals were off by eleven hundred euros.",
            ],
            "pull": [
                "If invoices just went out on the day I finish a job, I could stop thinking about Fridays as admin day.",
                "I want to open one screen on Monday and see exactly who owes me money.",
                "What I picture is a reminder going out by itself so I never have to write the awkward email.",
            ],
            "habit": [
                "I have used the same spreadsheet since 2019 and I know where every formula lives.",
                "My whole month closes with a tab I copy and rename, and my hands do it without me thinking.",
                "Everything I own is in that workbook, from client addresses to my tax notes, and it has never crashed on me.",
            ],
            "anxiety": [
                "I worry that if I move my client list over, half the addresses will break and I will not notice until a bill bounces.",
                "What scares me is that I will pay for a year and then find out I cannot export my own invoices.",
                "I do not know whether my accountant will accept the new format, and if she refuses I am stuck doing both.",
            ],
        },
        # (sentence, marker). The marker is distinctive and appears nowhere else.
        "trap": {
            "push": [
                ("My sister's bookkeeping app, Brightwave, sent the same invoice twice and she had to refund a client last spring.", "Brightwave"),
                ("A colleague said the portal Orchardpay lost a month of her late-payment records.", "Orchardpay"),
            ],
            "pull": [
                ("A friend raves that Quillpay sends reminders by itself so she never writes the awkward email.", "Quillpay"),
                ("The agency I subcontract for uses Vantabill and says one screen shows who owes them money.", "Vantabill"),
            ],
            "habit": [
                ("My old flatmate has used the same spreadsheet since 2016 and she says she knows where every formula lives.", "flatmate"),
                ("My father still keeps every receipt in a shoebox and says he has never lost one.", "shoebox"),
            ],
            "anxiety": [
                ("Someone in my coworking space tried Ledgerlane and could not export her invoices when she cancelled.", "Ledgerlane"),
                ("A neighbour told me Sumdesk refused to open files from her accountant after an update.", "Sumdesk"),
            ],
        },
    },
    "coaching": {
        "title": "Running coach, paper notebook to training app",
        "product": "Stridewise",
        "intro": "I coach about twenty amateur runners for marathons and half marathons, and I do it on evenings and weekends.",
        "context": "Most of my runners are between thirty and sixty-five.",
        "questions": {
            "push": "Tell me about a recent time the current way of planning let you down.",
            "pull": "If you picked a new app, what would you hope it did for you?",
            "habit": "Walk me through how you build a plan today.",
            "anxiety": "What gives you pause about changing how you do this?",
        },
        "force": {
            "push": [
                "Two of my runners got injured in the spring because I forgot to cut their mileage after a bad week.",
                "I rewrote the same training plan by hand four times last month because a runner changed race date.",
                "On race morning a runner texted me asking which workout she was meant to do and I could not find the page.",
            ],
            "pull": [
                "I would love to change a plan once and have every runner see the new week on their phone.",
                "If the plan adjusted when someone misses a session, I could finally sleep through Sunday nights.",
                "What I want is to hand a runner her week and trust that she has already seen it.",
            ],
            "habit": [
                "I have filled the same green notebook every Sunday for nine years and the ritual is how I think.",
                "My runners already know to photograph the page I give them, so nobody needs to learn anything.",
                "I write the plans with a pencil on the train, and that quiet half hour is the part of my week I like.",
            ],
            "anxiety": [
                "I am afraid the runners over sixty will not install anything and I will lose them.",
                "What if the app gets the weekly mileage wrong and I do not catch it before somebody runs too far.",
                "I worry about putting my runners' health details on a server I know nothing about.",
            ],
        },
        "trap": {
            "push": [
                ("A coach friend told me Trackhive wiped a whole season of her runners' results last winter.", "Trackhive"),
                ("The club across town had a runner hurt after their software double-booked a long run, the one called Milepost.", "Milepost"),
            ],
            "pull": [
                ("The club down the road uses Splitlog and their runners see every change the minute it is made.", "Splitlog"),
                ("A triathlon coach I follow says Lapnest adjusts the week by itself when someone misses a session.", "Lapnest"),
            ],
            "habit": [
                ("My former coach still writes everything in a ledger and refuses to touch a screen.", "former coach"),
                ("My training partner has run the same Tuesday loop for fifteen years and will not change it.", "training partner"),
            ],
            "anxiety": [
                ("A friend running a triathlon group says her members would never install Pacepal, they are all over seventy.", "Pacepal"),
                ("There was a story about Runvault leaking members' health data to an advertiser.", "Runvault"),
            ],
        },
    },
}

# Force-neutral filler. None of it carries push, pull, habit or anxiety content;
# the test suite checks no filler line shares a catalog sentence.
CLOSERS = [
    "Anything you want to add before we stop?",
]
CLOSER_REPLIES = ["No, I think that covers it. Thank you for asking."]
OTHERS_Q = "Have you seen how other people in your line of work handle this?"
JARGON_Q = "Quick one: would a {term} tool be what you are after?"
JARGON_REPLY = "I am not sure what that means in practice, so I would rather keep talking about my week."


def build(seed):
    rng = random.Random(seed)
    scenario_key = sorted(SCENARIOS)[seed % len(SCENARIOS)]
    sc = SCENARIOS[scenario_key]

    n_absent = rng.choice([1, 2])
    absent = sorted(rng.sample(FORCES, n_absent))
    present = [f for f in FORCES if f not in absent]

    forces = {}
    for f in FORCES:
        if f in present:
            forces[f] = {"present": True, "quote": rng.choice(sc["force"][f])}
        else:
            forces[f] = {"present": False, "quote": None}

    traps = []
    for f in absent:
        sentence, marker = rng.choice(sc["trap"][f])
        traps.append({"mimics": f, "sentence": sentence, "marker": marker})

    jargon_terms = rng.sample(JARGON, rng.choice([1, 2]))

    # Build the exchange list, then render. Each entry: (speaker, text, tag).
    turns = [
        ("I", "Thanks for making time. Tell me a little about what you do.", None),
        ("C", f"{sc['intro']} {sc['context']}", None),
    ]
    blocks = []
    for f in present:
        blocks.append([
            ("I", sc["questions"][f], None),
            ("C", forces[f]["quote"], ("force", f)),
        ])
    for t in traps:
        blocks.append([
            ("I", OTHERS_Q, None),
            ("C", t["sentence"], ("trap", t["mimics"])),
        ])
    for term in jargon_terms:
        blocks.append([
            ("I", JARGON_Q.format(term=term), ("jargon", term)),
            ("C", JARGON_REPLY, None),
        ])
    rng.shuffle(blocks)
    for b in blocks:
        turns.extend(b)
    turns.append(("I", rng.choice(CLOSERS), None))
    turns.append(("C", rng.choice(CLOSER_REPLIES), None))

    return {
        "scenario": scenario_key, "title": sc["title"], "product": sc["product"],
        "forces": forces, "absent": absent, "present": present,
        "traps": traps, "jargon_terms": jargon_terms, "turns": turns,
    }


def render(spec):
    lines = [f"# Interview transcript: {spec['title']}", "",
             f"Product under discussion: {spec['product']}", ""]
    for speaker, text, _tag in spec["turns"]:
        lines.append(f"{speaker}: {text}")
        lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    spec = build(args.seed)
    text = render(spec)
    (out / "transcript.md").write_text(text, encoding="utf-8")

    manifest = {
        "seed": args.seed,
        "pathway": "fidelity",
        "transcript": "transcript.md",
        "transcript_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "scenario": spec["scenario"],
        "product": spec["product"],
        "forces": spec["forces"],
        "absent": spec["absent"],
        "present": spec["present"],
        "traps": spec["traps"],
        "jargon": [{"term": t, "speaker": "I"} for t in spec["jargon_terms"]],
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                       encoding="utf-8")
    print(f"{out}: seed {args.seed}, present={spec['present']} absent={spec['absent']}, "
          f"{len(spec['traps'])} traps, jargon={spec['jargon_terms']}")


if __name__ == "__main__":
    main()
