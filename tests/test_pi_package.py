"""The pi package manifest, checked against the files it claims to expose.

Pi resolves a package by reading the `pi` key in `package.json` and turning each
entry into real resource paths. Nothing in that key is verified at install time:
a typo or a renamed skill directory produces a package that installs cleanly and
silently loads fewer skills than it promises, which looks identical to success
until someone counts. So the manifest is checked here instead.

Two host details this file encodes, both read from the hosts' source:

- Pi core reads only `extensions`, `skills`, `prompts`, and `themes` from the
  `pi` key. It has no concept of an agent directory, so the bundled
  `synthetic-respondent` agent is declared under `pi.subagents.agents`, which
  `pi-subagents` reads. Declaring it anywhere else would be inert.
- The package root must be the repository root. A pi `git:` source names a
  repository (`host/owner/repo`) and cannot address a subdirectory, so
  `package.json` lives here and points into `humane/`.

Run:  python3 -m pytest tests/ -v
"""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "package.json"
PLUGIN = ROOT / "humane" / ".claude-plugin" / "plugin.json"
SKILLS_DIRS = [ROOT / "humane" / "skills", ROOT / "humane-craft" / "skills"]
AGENTS_DIR = ROOT / "humane" / "agents"


def manifest():
    return json.loads(PACKAGE.read_text(encoding="utf-8"))


def discover_skills(directory):
    """Mirror pi's discovery: a directory containing SKILL.md is one skill."""
    return sorted(p.parent.name for p in directory.glob("*/SKILL.md"))


class TestPiManifest(unittest.TestCase):
    def setUp(self):
        self.manifest = manifest()

    def test_package_json_is_valid_and_named_for_the_repo(self):
        self.assertEqual(self.manifest["name"], "humane-agentic-design")
        self.assertIn("pi", self.manifest, "no `pi` key — pi would fall back to convention dirs and find no skills")

    def test_package_is_discoverable_as_a_pi_package(self):
        keywords = self.manifest.get("keywords", [])
        self.assertIn("pi-package", keywords, "without the keyword the package is not eligible for the pi gallery")

    def test_pi_key_declares_only_fields_pi_core_reads(self):
        allowed = {"extensions", "skills", "prompts", "themes", "subagents"}
        unknown = set(self.manifest["pi"]) - allowed
        self.assertEqual(unknown, set(), f"pi core ignores these keys entirely, so they would be inert: {sorted(unknown)}")

    def test_declared_skill_path_exists(self):
        entries = self.manifest["pi"].get("skills")
        self.assertTrue(entries, "`pi.skills` is empty — the package would load nothing")
        for entry in entries:
            resolved = (ROOT / entry).resolve()
            self.assertTrue(resolved.is_dir(), f"`pi.skills` entry {entry} does not resolve to a directory")

    def test_declared_skills_cover_the_whole_package(self):
        declared = set()
        for entry in self.manifest["pi"]["skills"]:
            declared |= set(discover_skills((ROOT / entry).resolve()))
        shipped = set()
        for directory in SKILLS_DIRS:
            shipped |= set(discover_skills(directory))
        self.assertEqual(declared, shipped)

    def test_every_packaged_skill_is_reachable(self):
        """A path that misses one skill silently ships a smaller package."""
        declared = set()
        for entry in self.manifest["pi"]["skills"]:
            declared |= set(discover_skills((ROOT / entry).resolve()))
        self.assertEqual(len(declared), 21, f"expected 21 skills (17 core + 4 craft), the manifest reaches {len(declared)}")

    def test_declared_agent_path_exists_and_holds_the_agent(self):
        """pi-subagents reads `pi.subagents.agents`; misspelling it ships no agent."""
        entries = self.manifest["pi"].get("subagents", {}).get("agents")
        self.assertTrue(entries, "the bundled synthetic-respondent agent is declared nowhere pi-subagents would look")
        found = set()
        for entry in entries:
            resolved = (ROOT / entry).resolve()
            self.assertTrue(resolved.is_dir(), f"agent entry {entry} does not resolve to a directory")
            found |= {p.name for p in resolved.glob("*.md")}
        self.assertIn("synthetic-respondent.md", found)
        self.assertEqual(len(found), len(list(AGENTS_DIR.glob("*.md"))), "an agent file is unreachable through the manifest")

    def test_version_agrees_with_the_plugin_and_changelog(self):
        plugin = json.loads(PLUGIN.read_text(encoding="utf-8"))["version"]
        self.assertEqual(
            self.manifest["version"],
            plugin,
            f"package.json says {self.manifest['version']}, plugin.json says {plugin} — "
            "the changelog contract keys off plugin.json, so a pi release would tag the wrong version",
        )
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        top = re.search(r"^## (\d+\.\d+\.\d+) — ", changelog, re.MULTILINE)
        self.assertIsNotNone(top, "no version heading found in CHANGELOG.md")
        self.assertEqual(self.manifest["version"], top.group(1))

    def test_no_runtime_dependencies(self):
        """The package is skill trees only; a dependency would need an install step."""
        self.assertNotIn("dependencies", self.manifest)
        self.assertNotIn("peerDependencies", self.manifest)


if __name__ == "__main__":
    unittest.main()
