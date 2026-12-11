#!/usr/bin/env python3
"""Replay the F2 plain HTML pickup walkthrough in a real browser."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from uuid import uuid4


FIXTURE = Path(__file__).resolve().parent / "fixtures" / "redesign"
PICKUP = ("Locker C-17", "Pickup code 4826")
OTHER_PICKUP = ("Locker B-04", "Pickup code 9173")
READ_PAGE = """({
    width: innerWidth,
    height: innerHeight,
    touchPoints: navigator.maxTouchPoints,
    overflow: document.documentElement.scrollWidth > innerWidth,
    text: document.body.innerText,
    openDisclosures: [...document.querySelectorAll("details[open]")].map(detail => detail.innerText)
})"""


def walk(page, evidence, tier, control):
    session = f"f2-{tier}-{uuid4().hex[:12]}"
    evidence.mkdir(parents=True)

    def run(*command):
        result = subprocess.run(
            ["agent-browser", "--session", session, "--config",
             str(evidence.parents[1] / "browser.json"), *command],
            capture_output=True, text=True, timeout=30,
        )
        receipt = {"session": session, "command": command, "exit": result.returncode,
                   "stdout": result.stdout, "stderr": result.stderr}
        with (evidence / "commands.jsonl").open("a", encoding="utf-8") as log:
            log.write(json.dumps(receipt) + "\n")
        if result.returncode:
            raise RuntimeError(f"{tier} {' '.join(command)}: {result.stderr or result.stdout}")
        return result.stdout

    def capture(step):
        run("snapshot", "-i")
        run("screenshot", str(evidence / f"{step}.png"))
        return json.loads(run("eval", READ_PAGE))

    try:
        run("--args", "--disable-background-networking,--disable-component-update,--disable-sync",
            "open", "about:blank")
        run("set", "offline", "on")
        if tier == "desktop":
            run("set", "viewport", "1440", "900")
        else:
            run("set", "device", "iPhone 14")
        run("open", page.as_uri())
        entry = capture("entry")
        run("find", "text", control, "click")
        result = capture("pickup")
        errors = json.loads(run("errors", "--json"))["data"]["errors"]
        console = json.loads(run("console", "--json"))["data"]["messages"]
    finally:
        run("close")

    size = (1440, 900) if tier == "desktop" else (390, 844)
    if any((step["width"], step["height"]) != size or step["overflow"]
           for step in (entry, result)):
        raise ValueError(f"{tier}: wrong viewport or horizontal overflow")
    if errors or any(message.get("type") == "error" for message in console):
        raise ValueError(f"{tier}: browser errors, see {evidence / 'commands.jsonl'}")
    if entry["openDisclosures"] or any(detail in entry["text"] for detail in PICKUP + OTHER_PICKUP):
        raise ValueError(f"{tier}: pickup details were visible before opening a disclosure")
    return {"entry": entry, "pickup": result}


def evaluate(output, candidate):
    output.mkdir(parents=True, exist_ok=False)
    (output / "browser.json").write_text("{}", encoding="utf-8")
    page = output / "index.html"
    report = {}
    for phase, source, control in (
        ("baseline", FIXTURE / "baseline.html", "Pickup instructions"),
        ("rewalk", candidate, "Cedar pickup details"),
    ):
        shutil.copyfile(source, page)
        report[phase] = {}
        for tier in ("desktop", "phone"):
            observed = walk(page, output / phase / tier, tier, control)
            visible = observed["pickup"]["text"]
            if phase == "baseline":
                if "Enter the code" not in visible or any(detail in visible for detail in PICKUP):
                    raise ValueError(f"{tier}: baseline did not reproduce the blocked lookup")
                observed["outcome"] = "blocked"
            else:
                disclosures = observed["pickup"]["openDisclosures"]
                if (len(disclosures) != 1
                        or not all(detail in disclosures[0] and detail in visible
                                   for detail in ("Cedar", *PICKUP))):
                    raise ValueError(f"{tier}: Cedar's open disclosure did not show its locker and code")
                if any(detail in visible for detail in OTHER_PICKUP):
                    raise ValueError(f"{tier}: another reservation's details were also visible")
                observed["outcome"] = "completed"
            report[phase][tier] = observed
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory for browser evidence")
    parser.add_argument("--candidate", type=Path, default=FIXTURE / "reference.html",
                        help="standalone HTML implementing the accepted prototype")
    args = parser.parse_args()
    try:
        evaluate(args.out.resolve(), args.candidate)
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"F2 eval failed: {error}\nEvidence directory: {args.out}\n")
    print(f"F2 passed on desktop and phone-sized viewports. Evidence: {args.out / 'report.json'}")


if __name__ == "__main__":
    main()
