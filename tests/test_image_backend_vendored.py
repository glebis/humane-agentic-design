"""Image-backend discovery is vendored, not shared, and the copies must match.

Skills install independently, so brandkit and design-tokens cannot import
brand-illustrate's code. Each carries its own copy of `image_backend.py`. Before
this file existed there were three discovery implementations, and only one read
the `image_backend` setting. Identical copies are what keeps them one adapter.

Run:  python3 -m pytest tests/ -v
"""

import unittest

from test_skill_frontmatter import CRAFT_SKILLS_DIR, ROOT, SKILLS_DIR

COPIES = [
    CRAFT_SKILLS_DIR / "brand-illustrate" / "scripts" / "image_backend.py",
    CRAFT_SKILLS_DIR / "brandkit" / "scripts" / "image_backend.py",
    SKILLS_DIR / "design-tokens" / "scripts" / "dtokens" / "image_backend.py",
]


class TestVendoredImageBackend(unittest.TestCase):
    def test_every_copy_exists(self):
        for path in COPIES:
            with self.subTest(copy=str(path.relative_to(ROOT))):
                self.assertTrue(path.is_file(), f"missing vendored copy: {path}")

    def test_copies_are_identical(self):
        reference = COPIES[0].read_bytes()
        for path in COPIES[1:]:
            with self.subTest(copy=str(path.relative_to(ROOT))):
                self.assertEqual(
                    path.read_bytes(),
                    reference,
                    f"{path} differs from {COPIES[0]}. Edit one copy, then copy "
                    "it over the others — discovery must resolve the same way in "
                    "every skill.",
                )

    def test_no_other_discovery_table_survives(self):
        # The old per-skill tables hard-coded ~/.claude/skills paths, which
        # made generation Claude-only and ignored the `image_backend` setting.
        for path in (CRAFT_SKILLS_DIR / "brandkit" / "scripts" / "brandkit.py",
                     CRAFT_SKILLS_DIR / "brand-illustrate" / "scripts" / "illustrate.py"):
            with self.subTest(file=path.name):
                self.assertNotIn("_BACKEND_CANDIDATES", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
