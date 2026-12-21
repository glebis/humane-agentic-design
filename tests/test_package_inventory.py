"""Catch the checkout/package drift that split the 21-skill release."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = set("""using-humane setup jtbd prototype data-visualisation editorial-design art-direction photo-direction persona-review respondent-panel
design-tokens type-specimen layout-rules ux-writing typography
semantic-micro-interactions narrative-scrollytelling sound-effects
nielsen-heuristics walkthrough review before-after brandkit brand-illustrate
design-frameworks""".split())


CRAFT = {"brandkit", "brand-illustrate", "type-specimen", "sound-effects"}


def test_readme_inventory_matches_complete_package():
    core = {p.parent.name for p in (ROOT / "humane/skills").glob("*/SKILL.md")}
    craft = {p.parent.name for p in (ROOT / "humane-craft/skills").glob("*/SKILL.md")}
    documented = set(re.findall(r"^\| `([\w-]+)` \|", (ROOT / "README.md").read_text(), re.M))
    assert craft == CRAFT
    assert core == EXPECTED - CRAFT
    assert documented == core | craft


def test_both_hosts_load_the_packaged_guidance():
    assert "humane/AGENTS.md" in (ROOT / "AGENTS.md").read_text()
    assert "@humane/AGENTS.md" in (ROOT / "CLAUDE.md").read_text()
    guide = (ROOT / "humane/AGENTS.md").read_text()
    for name in EXPECTED:
        assert f"| `{name}` |" in guide
    review = ROOT / "humane/skills/review/SKILL.md"
    assert "../../AGENTS.md" in review.read_text()
    assert (review.parent / "../../AGENTS.md").resolve().is_file()


def test_new_provider_dependency_reference_and_license_ship():
    assert (ROOT / "humane/skills/setup/references/secrets.md").is_file()
    assert (ROOT / "humane/LICENSE").read_bytes() == (ROOT / "LICENSE").read_bytes()


def test_adapter_and_new_skills_are_connected():
    # The legacy development tree lacked the adapter; retain it while adding
    # typography to review and the other new skills to task verification.
    from test_skill_frontmatter import parse_frontmatter
    skills = ROOT / "humane/skills"
    review = parse_frontmatter(skills / "review/SKILL.md")
    assert "typography" in review["orchestrates"]
    assert {"from": "design-frameworks"} in review["accepts"]
    walk = parse_frontmatter(skills / "walkthrough/SKILL.md")
    accepted = {entry["from"] for entry in walk["accepts"]}
    for name in ("sound-effects", "semantic-micro-interactions", "narrative-scrollytelling"):
        assert name in accepted


def test_publication_handoff_can_start_with_data_or_copy():
    from test_skill_frontmatter import parse_frontmatter
    skills = ROOT / "humane/skills"
    def routes(name):
        return {edge['to'] for edge in parse_frontmatter(skills / name / 'SKILL.md')['handoffs']}
    assert {'data-visualisation', 'editorial-design'} <= routes('jtbd')
    assert 'editorial-design' in routes('data-visualisation')
    assert 'data-visualisation' in routes('editorial-design')
    for owner in ('data-visualisation', 'editorial-design'):
        assert 'art-direction' in routes(owner)
        assert owner in routes('art-direction')

def test_photography_round_trip():
    from test_skill_frontmatter import parse_frontmatter
    for source, target in [('art-direction', 'photo-direction'), ('photo-direction', 'art-direction')]:
        metadata = parse_frontmatter(ROOT / 'humane/skills' / source / 'SKILL.md')
        assert target in {edge['to'] for edge in metadata['handoffs']}
