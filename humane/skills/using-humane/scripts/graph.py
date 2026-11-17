#!/usr/bin/env python3
"""Read the handoff graph declared in every skill's frontmatter and print routes.

Claude Code's loader ignores the `handoffs:` / `accepts:` / `orchestrates:` keys
— they exist so the cycle's shape is data rather than prose spread across
every skill file. This script is what turns that data back into an answer to the
only question that matters mid-cycle: *I just finished X, what now?*

    python3 graph.py --from layout-rules   # what layout-rules hands to, and when
    python3 graph.py --to ux-writing       # who hands into ux-writing, and when
    python3 graph.py                       # the whole graph
    python3 graph.py --mermaid             # the whole graph as a mermaid diagram

Standard library only, deliberately: PyYAML is not stdlib, and this must run on
a machine that has nothing installed. The blocks are a fixed shape written by
this repo's own tests, so they are parsed directly rather than as general YAML.
"""

import argparse
import re
import sys
from pathlib import Path

# scripts/ -> using-humane/ -> skills/
SKILLS_DIR = Path(__file__).resolve().parent.parent.parent
PLUGIN_ROOT = SKILLS_DIR.parent
# humane ships as two plugins: `humane` (core) and `humane-craft`. A handoff to
# a skill in the other plugin carries `plugin: <name>` in its entry. These are
# the places the other plugin may sit beside this one: a repo checkout keeps
# both side by side; an installed plugin cache keeps <name>/<version>/.
SIBLING_PLUGINS = ("humane", "humane-craft")


def package_name(root):
    try:
        import json
        return json.loads((root / ".claude-plugin" / "plugin.json").read_text())["name"]
    except (OSError, ValueError, KeyError):
        return root.name


def skill_dirs():
    """This plugin's skills dir first, then any sibling humane plugin found."""
    dirs = [(package_name(PLUGIN_ROOT), SKILLS_DIR)]
    seen = {dirs[0][0]}
    for name in SIBLING_PLUGINS:
        if name in seen:
            continue
        candidates = [PLUGIN_ROOT.parent / name / "skills"]
        candidates += sorted(PLUGIN_ROOT.parent.parent.glob(f"{name}/*/skills"), reverse=True)
        for c in candidates:
            if c.is_dir():
                dirs.append((name, c))
                seen.add(name)
                break
    return dirs


def parse_skill(path):
    """Return {name, handoffs: [(to, when)], accepts: [from], orchestrates: [name]}.

    Only the graph keys are read. Anything else in the frontmatter is ignored,
    including the description, which is long and irrelevant here.
    """
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        return None

    skill = {
        "name": path.parent.name,
        "handoffs": [],
        "accepts": [],
        "orchestrates": [],
        "plugins": {},  # target skill -> plugin, for cross-plugin handoffs
    }
    section = None
    for line in match.group(1).splitlines():
        top = re.match(r"^([a-z]+):\s*$", line)
        if top:
            section = top.group(1) if top.group(1) in skill else None
            continue
        if re.match(r"^[a-zA-Z_-]+:", line):  # any other top-level key ends the section
            section = None
            continue
        if section is None:
            continue

        if section == "handoffs":
            to = re.match(r"^\s*-\s*to:\s*(.+?)\s*$", line)
            if to:
                skill["handoffs"].append([to.group(1), ""])
                continue
            when = re.match(r"^\s*when:\s*(.+?)\s*$", line)
            if when and skill["handoffs"]:
                skill["handoffs"][-1][1] = when.group(1).strip('"')
            plugin = re.match(r"^\s*plugin:\s*(.+?)\s*$", line)
            if plugin and skill["handoffs"]:
                skill["plugins"][skill["handoffs"][-1][0]] = plugin.group(1)
        elif section == "accepts":
            src = re.match(r"^\s*-\s*from:\s*(.+?)\s*$", line)
            if src:
                skill["accepts"].append(src.group(1))
        elif section == "orchestrates":
            item = re.match(r"^\s*-\s*(.+?)\s*$", line)
            if item:
                skill["orchestrates"].append(item.group(1))

    return skill


def load():
    skills = {}
    for package, directory in skill_dirs():
        for path in sorted(directory.glob("*/SKILL.md")):
            parsed = parse_skill(path)
            if parsed and parsed["name"] not in skills:
                parsed["package"] = package
                skills[parsed["name"]] = parsed
    return skills


def q(name, skills, via=None):
    """`plugin:skill`, noting when the other plugin is not installed here."""
    if name in skills:
        return f"{skills[name]['package']}:{name}"
    plugin = (via or {}).get(name, "humane")
    return f"{plugin}:{name} (separate plugin, not installed here — the route ends unless it is)"


def unknown(name, skills):
    print(f"no skill named `{name}`. Known: {', '.join(sorted(skills))}", file=sys.stderr)
    return 2


def show_from(name, skills):
    if name not in skills:
        return unknown(name, skills)
    skill = skills[name]
    if skill["orchestrates"]:
        print(f"`{q(name, skills)}` orchestrates (calls, and consolidates the findings of):")
        for target in skill["orchestrates"]:
            print(f"  {q(target, skills)}")
        print()
    if not skill["handoffs"]:
        print(f"`{q(name, skills)}` declares no handoffs — it is a terminal step.")
        return 0
    print(f"After `{q(name, skills)}`, hand off to:")
    for target, when in skill["handoffs"]:
        print(f"  {q(target, skills, skill['plugins'])}")
        print(f"      when {when}")
    return 0


def show_to(name, skills):
    if name not in skills:
        return unknown(name, skills)
    inbound = [
        (other, when)
        for other, skill in skills.items()
        for target, when in skill["handoffs"]
        if target == name
    ]
    callers = [other for other, s in skills.items() if name in s["orchestrates"]]
    if callers:
        print(f"`{q(name, skills)}` is orchestrated by: {', '.join(q(c, skills) for c in callers)}")
        print()
    if not inbound:
        print(f"Nothing hands into `{q(name, skills)}` — it is an entry point.")
        return 0
    print(f"Hands into `{q(name, skills)}`:")
    for other, when in sorted(inbound):
        print(f"  {q(other, skills)}")
        print(f"      when {when}")
    return 0


def show_all(skills):
    for name in sorted(skills):
        skill = skills[name]
        if not (skill["handoffs"] or skill["orchestrates"]):
            continue
        print(q(name, skills))
        for target in skill["orchestrates"]:
            print(f"  calls    {q(target, skills)}")
        for target, when in skill["handoffs"]:
            print(f"  hands to {q(target, skills, skill['plugins'])} — when {when}")
        print()
    # The router reads the graph; it is not a step in it, so it is not a
    # skill anyone is missing a route to.
    isolated = sorted(
        n
        for n, s in skills.items()
        if n != "using-humane" and not (s["handoffs"] or s["accepts"] or s["orchestrates"])
    )
    if isolated:
        print(f"standalone (no declared route): {', '.join(isolated)}")
    return 0


def show_mermaid(skills):
    print("flowchart LR")
    for name in sorted(skills):
        for target, _ in skills[name]["handoffs"]:
            print(f"    {name} --> {target}")
        for target in skills[name]["orchestrates"]:
            print(f"    {name} -.calls.-> {target}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--from", dest="source", metavar="SKILL", help="what this skill hands to")
    parser.add_argument("--to", dest="target", metavar="SKILL", help="who hands into this skill")
    parser.add_argument("--mermaid", action="store_true", help="print the whole graph as mermaid")
    args = parser.parse_args()

    skills = load()
    if not skills:
        print(f"no skills found under {SKILLS_DIR}", file=sys.stderr)
        return 1
    if args.source:
        return show_from(args.source, skills)
    if args.target:
        return show_to(args.target, skills)
    if args.mermaid:
        return show_mermaid(skills)
    return show_all(skills)


if __name__ == "__main__":
    sys.exit(main())
