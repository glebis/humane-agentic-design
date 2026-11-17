"""The handoff graph between skills, declared in frontmatter and checked here.

Claude Code's loader ignores these keys — nothing auto-runs the next skill.
Their value is that the graph becomes data instead of prose scattered across
every skill file, so a handoff naming a skill that does not exist, or one the
receiving skill has never heard of, fails a test instead of being discovered by
a user mid-cycle.

The contract, both keys optional:

    handoffs:                       # what this skill hands to, and when
      - to: design-tokens
        when: a direction wins and needs to become a token set
    accepts:                        # who may hand to this skill
      - from: brandkit

Reciprocity is the point. `brandkit` claiming a handoff into `design-tokens`
means nothing unless `design-tokens` acknowledges it — an unacknowledged edge is
one skill reaching across an ownership boundary the other never opened. Cycles
are legal: humane is a cycle, and `before-after` → `jtbd` closing it is correct.

Run:  python3 -m pytest tests/ -v
"""

import re
import unittest

from test_skill_frontmatter import parse_frontmatter, plugin_of, skill_files

# Skills a person may start at with nothing upstream. Every other skill must be
# reachable through a declared handoff or an `orchestrates:` call, or it only
# exists for whoever already knows its trigger words.
ENTRY_POINTS = {
    "using-humane": "the router itself",
    "setup": "environment before any method step",
    "brandkit": "a brand that does not exist yet has nothing upstream",
    "narrative-scrollytelling": "a scroll story is commissioned directly",
}

# Skills whose output is final for the method: nothing is owed after them, so
# they may declare no handoff. Everything else must say where its work goes next.
TERMINALS = {
    "using-humane": "names the next skill; never performs work itself",
    "typography": "the last mechanical pass on settled text",
    "type-specimen": "chooses a face and stops; design-tokens owns it from there",
    "brand-illustrate": "ships assets; no humane domain reviews imagery yet",
}

# Words that, in a SKILL.md body, mean "this work goes to that skill next".
ROUTE_VERB = re.compile(
    r"\b(?:hand(?:s|ed|ing)?|handoff|route[sd]?|defers? to|offer(?:s|ed)?)\b", re.I
)
# A clause after these words describes some other skill, not this one's route.
ROUTE_CLAUSE_END = re.compile(r"\b(?:which|alongside)\b")
SKILL_TICK = re.compile(r"`(?:humane:)?([a-z][a-z0-9-]*)`")


def body_of(name):
    path = next(p for p in skill_files() if p.parent.name == name)
    text = path.read_text(encoding="utf-8")
    body = text.split("\n---\n", 1)[-1]
    return re.sub(r"```.*?```", "", body, flags=re.S)


def prose_routes(name):
    """Yield (target, sentence) for every skill this body says it routes work to."""
    body = body_of(name)
    blocks = re.split(r"\n\s*\n|\n(?=\|)|\n(?=- )", body)
    for block in blocks:
        for sentence in re.split(r"(?<=[.;])\s+", block.replace("\n", " ")):
            match = ROUTE_VERB.search(sentence)
            if not match:
                continue
            tail = sentence[match.end():]
            cut = ROUTE_CLAUSE_END.search(tail)
            if cut:
                tail = tail[: cut.start()]
            for target in SKILL_TICK.findall(tail):
                yield target, sentence.strip()


def graph():
    """Return {skill_name: frontmatter} for every skill in both plugins.

    Each entry also carries `_plugin` and `_path`, set here, not in the file."""
    out = {}
    for path in skill_files():
        data = parse_frontmatter(path)
        data["_plugin"] = plugin_of(path)
        data["_path"] = path
        out[path.parent.name] = data
    return out


def edges(data):
    """Yield (to, when) for each declared handoff, validating the entry shape."""
    for entry in data.get("handoffs") or []:
        if not isinstance(entry, dict):
            raise AssertionError(f"handoff entry is {entry!r}, expected a mapping with `to:`")
        yield entry.get("to"), entry.get("when")


def sources(data):
    """Yield each `from:` this skill acknowledges, validating the entry shape."""
    for entry in data.get("accepts") or []:
        if not isinstance(entry, dict):
            raise AssertionError(f"accepts entry is {entry!r}, expected a mapping with `from:`")
        yield entry.get("from")


class TestSkillGraph(unittest.TestCase):
    def setUp(self):
        self.skills = graph()

    def test_there_are_skills_to_check(self):
        self.assertGreater(len(self.skills), 0, "no skills found")

    def test_some_skill_declares_a_handoff(self):
        # Without this, every test below passes vacuously the day the key is
        # renamed or the frontmatter stops parsing the way we expect.
        declared = [name for name, data in self.skills.items() if data.get("handoffs")]
        self.assertGreater(len(declared), 0, "no skill declares `handoffs:` — is the key misspelled?")

    def test_handoff_entries_are_well_formed(self):
        for name, data in self.skills.items():
            with self.subTest(skill=name):
                for target, when in edges(data):
                    self.assertTrue(target, f"{name}: a handoff entry has no `to:`")
                    self.assertTrue(
                        when,
                        f"{name}: handoff to `{target}` has no `when:` — a handoff "
                        "without its condition is not a rule, it is a suggestion",
                    )
                for source in sources(data):
                    self.assertTrue(source, f"{name}: an accepts entry has no `from:`")

    def test_handoff_targets_exist(self):
        for name, data in self.skills.items():
            with self.subTest(skill=name):
                for target, _ in edges(data):
                    self.assertIn(
                        target,
                        self.skills,
                        f"{name}: hands off to `{target}`, which is not a skill in this plugin",
                    )

    def test_accepts_sources_exist(self):
        for name, data in self.skills.items():
            with self.subTest(skill=name):
                for source in sources(data):
                    self.assertIn(
                        source,
                        self.skills,
                        f"{name}: accepts from `{source}`, which is not a skill in this plugin",
                    )

    def test_no_skill_hands_off_to_itself(self):
        for name, data in self.skills.items():
            with self.subTest(skill=name):
                targets = [t for t, _ in edges(data)]
                self.assertNotIn(name, targets, f"{name}: hands off to itself")

    def test_every_handoff_is_acknowledged_by_its_receiver(self):
        for name, data in self.skills.items():
            for target, _ in edges(data):
                if target not in self.skills:
                    continue  # reported by test_handoff_targets_exist
                with self.subTest(edge=f"{name} -> {target}"):
                    self.assertIn(
                        name,
                        list(sources(self.skills[target])),
                        f"`{name}` hands off to `{target}`, but `{target}` does not "
                        f"list `- from: {name}` under `accepts:`. Either add it there, "
                        f"or drop the handoff from `{name}` — an unacknowledged edge "
                        "is one skill reaching across a boundary the other never opened.",
                    )

    def test_every_accepted_source_actually_hands_off(self):
        # The mirror image: an `accepts:` entry nobody sends to is dead metadata
        # that reads as a live route.
        for name, data in self.skills.items():
            for source in sources(data):
                if source not in self.skills:
                    continue  # reported by test_accepts_sources_exist
                with self.subTest(edge=f"{source} -> {name}"):
                    self.assertIn(
                        name,
                        [t for t, _ in edges(self.skills[source])],
                        f"`{name}` accepts from `{source}`, but `{source}` declares no "
                        f"handoff to `{name}`. Remove the stale `accepts:` entry.",
                    )

    def test_orchestrated_skills_exist_and_are_not_confused_with_handoffs(self):
        # `orchestrates:` is deliberately a different key from `handoffs:`.
        # `review` calls its domain skills and consolidates their findings; it
        # does not hand work across an ownership boundary, so no reciprocity is
        # owed and the receiving skills stay unaware of it. Collapsing the two
        # would flatten the distinction the whole rule-ownership table rests on.
        for name, data in self.skills.items():
            with self.subTest(skill=name):
                orchestrated = data.get("orchestrates") or []
                for target in orchestrated:
                    self.assertIn(
                        target,
                        self.skills,
                        f"{name}: orchestrates `{target}`, which is not a skill in this plugin",
                    )
                self.assertNotIn(name, orchestrated, f"{name}: orchestrates itself")
                self.assertEqual(
                    len(orchestrated),
                    len(set(orchestrated)),
                    f"{name}: orchestrates the same skill twice",
                )
                overlap = set(orchestrated) & {t for t, _ in edges(data)}
                self.assertEqual(
                    overlap,
                    set(),
                    f"{name}: {sorted(overlap)} appears under both `orchestrates:` and "
                    "`handoffs:` — a skill is either called by this one or handed to, not both",
                )

    def linked(self, a, b):
        """True when a declared edge or orchestration connects a and b either way."""
        da, db = self.skills[a], self.skills[b]
        return (
            b in {t for t, _ in edges(da)}
            or a in {t for t, _ in edges(db)}
            or b in (da.get("orchestrates") or [])
            or a in (db.get("orchestrates") or [])
        )

    def test_every_skill_is_reachable_or_a_named_entry_point(self):
        inbound = {name: set() for name in self.skills}
        for name, data in self.skills.items():
            for target, _ in edges(data):
                inbound.setdefault(target, set()).add(name)
            for target in data.get("orchestrates") or []:
                inbound.setdefault(target, set()).add(name)
        for name in self.skills:
            if name in ENTRY_POINTS:
                continue
            with self.subTest(skill=name):
                self.assertTrue(
                    inbound[name],
                    f"`{name}` has no declared route in: no skill hands off to it "
                    "and none orchestrates it. Declare the edge in the sending "
                    "skill, or add it to ENTRY_POINTS with the reason.",
                )

    def test_every_skill_routes_on_or_is_a_named_terminal(self):
        for name, data in self.skills.items():
            if name in TERMINALS:
                continue
            with self.subTest(skill=name):
                self.assertTrue(
                    list(edges(data)) or data.get("orchestrates"),
                    f"`{name}` declares no handoff, so the graph has nowhere to go "
                    "after it. Declare where its work goes next, or add it to "
                    "TERMINALS with the reason.",
                )

    def test_routes_named_in_prose_are_declared(self):
        # The gap the edge tests above cannot see: a body that says "route
        # wording to `ux-writing`" while the frontmatter declares no such edge.
        # `using-humane` is skipped — it describes other skills' edges.
        for name in sorted(self.skills):
            if name == "using-humane":
                continue
            for target, sentence in prose_routes(name):
                if target not in self.skills or target in (name, "using-humane", "setup"):
                    continue
                with self.subTest(edge=f"{name} -> {target}"):
                    self.assertTrue(
                        self.linked(name, target),
                        f"`{name}` routes work to `{target}` in its prose but no "
                        f"edge connects them. Declare it in frontmatter.\n  {sentence[:160]}",
                    )

    def test_cross_plugin_routes_name_the_other_plugin(self):
        # A route into humane-craft only works when that plugin is installed.
        # The `plugin:` key is what lets graph.py say so instead of pointing at
        # a skill the user does not have.
        for name, data in self.skills.items():
            entries = [("to", e) for e in data.get("handoffs") or []]
            entries += [("from", e) for e in data.get("accepts") or []]
            for key, entry in entries:
                other = entry.get(key)
                if other not in self.skills:
                    continue
                theirs = self.skills[other]["_plugin"]
                with self.subTest(edge=f"{name} {key} {other}"):
                    if theirs == data["_plugin"]:
                        self.assertNotIn(
                            "plugin", entry,
                            f"{name}: `{other}` ships in the same plugin; drop `plugin:`",
                        )
                    else:
                        self.assertEqual(
                            entry.get("plugin"), theirs,
                            f"{name}: `{other}` ships in `{theirs}`; add `plugin: {theirs}` "
                            "to this entry",
                        )

    def test_handoffs_are_not_duplicated(self):
        for name, data in self.skills.items():
            with self.subTest(skill=name):
                targets = [t for t, _ in edges(data)]
                self.assertEqual(
                    len(targets), len(set(targets)), f"{name}: declares the same handoff twice"
                )
                froms = list(sources(data))
                self.assertEqual(
                    len(froms), len(set(froms)), f"{name}: accepts the same source twice"
                )


if __name__ == "__main__":
    unittest.main()
