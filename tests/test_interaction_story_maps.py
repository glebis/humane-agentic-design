"""Executable contracts for the two motion/story map templates."""
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_validator(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MICRO = load_validator(
    "micro_validator",
    ROOT / "humane/skills/semantic-micro-interactions/scripts/validate_map.py",
)
STORY = load_validator(
    "story_validator",
    ROOT / "humane/skills/narrative-scrollytelling/scripts/validate_map.py",
)


class TestInteractionMap(unittest.TestCase):
    def test_shipped_template_is_valid(self):
        path = ROOT / "humane/skills/semantic-micro-interactions/templates/interaction-map.json"
        self.assertEqual(MICRO.validate(json.loads(path.read_text())), [])

    def test_rejects_hover_only_required_content_and_audio_playback(self):
        data = {
            "version": 1,
            "interactions": [{
                "id": "help", "trigger": "hover", "intent": "reveal",
                "feedback": {"audio": {"src": "chime.mp3", "autoplay": True}},
                "equivalents": {}, "essential": False,
            }],
        }
        errors = MICRO.validate(data)
        self.assertTrue(any("hover" in error for error in errors))
        self.assertTrue(any("audio playback" in error for error in errors))


class TestStoryMap(unittest.TestCase):
    def test_shipped_template_is_valid(self):
        path = ROOT / "humane/skills/narrative-scrollytelling/templates/story-map.json"
        self.assertEqual(STORY.validate(json.loads(path.read_text())), [])

    def test_rejects_animation_only_meaning_and_unresolved_target(self):
        data = {
            "version": 1,
            "driver": "scroll-progress",
            "steps": [{"id": "only", "presentation": {"canvasText": "Required fact"}, "transition": {"to": "missing"}}],
            "scroll": {"mode": "native", "snap": "mandatory", "programmaticFocus": False},
            "fallback": {"noJs": "linear", "reducedMotion": "static", "noMotion": "linear"},
        }
        errors = STORY.validate(data)
        self.assertTrue(any("static semantic content" in error for error in errors))
        self.assertTrue(any("unknown step" in error for error in errors))
        self.assertTrue(any("unsupportedDriver" in error for error in errors))
        self.assertTrue(any("auditedOverride" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
