"""Named flows in `using-humane/references/flows.md` must run on declared edges.

A flow that names a step the graph cannot reach is the same bug as a route
written in prose: it reads as a path and does not exist. Each skill step must be
reachable from an earlier step (handoff or orchestration), unless it is marked
`*` (the user enters it directly) or is a `[gap: …]` (no owner yet, said aloud).

Run:  python3 -m pytest tests/ -v
"""

import re
import unittest

from test_skill_graph import edges, graph
from test_skill_frontmatter import SKILLS_DIR

FLOWS = SKILLS_DIR / "using-humane" / "references" / "flows.md"
STEP = re.compile(r"`[a-z][a-z0-9-]*\*?`|\[gap:[^\]]+\]")


def flows():
    """Yield every route, preserving its direct-entry and gap markers."""
    heading = None
    for line in FLOWS.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
        elif line.startswith("**Steps:**") and heading:
            yield heading, [step.strip("`") for step in STEP.findall(line)]


class TestFlows(unittest.TestCase):
    def setUp(self):
        self.skills = graph()
        self.flows = list(flows())

    def reach(self, name):
        data = self.skills[name]
        return {t for t, _ in edges(data)} | set(data.get("orchestrates") or [])

    def test_there_are_flows(self):
        self.assertGreaterEqual(len(self.flows), 1, f"no `**Steps:**` lines in {FLOWS}")

    def test_every_flow_skill_exists(self):
        for heading, steps in self.flows:
            for step in steps:
                if step.startswith("[gap:"):
                    continue
                skill = step.rstrip("*")
                with self.subTest(flow=heading, skill=skill):
                    self.assertIn(skill, self.skills, f"{heading}: `{skill}` is not a skill")

    def test_every_step_is_reachable_from_an_earlier_step(self):
        for heading, steps in self.flows:
            earlier = []
            for i, step in enumerate(steps):
                if step.startswith("[gap:"):
                    continue
                skill = step.rstrip("*")
                if i > 0 and not step.endswith("*") and skill in self.skills:
                    with self.subTest(flow=heading, step=skill):
                        sources = [s for s in earlier if skill in self.reach(s)]
                        self.assertTrue(
                            sources,
                            f"{heading}: no earlier step hands to or orchestrates "
                            f"`{skill}`. Declare the edge, or mark the step `{skill}*` "
                            "if the user enters it directly.",
                        )
                earlier.append(skill)

    def test_redesign_returns_both_implementations_to_review(self):
        routes = [steps for heading, steps in self.flows if heading.startswith("F2 ")]
        self.assertCountEqual(routes, [
            ["review", "prototype", "design-frameworks", "review"],
            ["review", "prototype", "[gap: project implementation]", "review*"],
        ])


if __name__ == "__main__":
    unittest.main()
