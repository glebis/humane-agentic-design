import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    "colours", Path(__file__).resolve().parents[1] / "scripts/colours.py"
)
colours = importlib.util.module_from_spec(spec)
spec.loader.exec_module(colours)


class ColourStudyTest(unittest.TestCase):
    png = b"\x89PNG\r\n\x1a\n"
    palette = ["#ABCDEF", "#101010", "#ee3344"]

    def test_self_contained(self):
        html = colours.build(self.png, self.palette)
        self.assertIn("data:image/png;base64,iVBORw0KGgo=", html)
        self.assertIn('"#ABCDEF"', html)
        self.assertNotIn("__PALETTE__", html)
        self.assertNotIn("<script src", html)

    def test_automatic_and_explicit_sizes(self):
        self.assertIn("initial=[]", colours.build(self.png))
        for count in (1, 2, 4, 18, 256):
            with self.subTest(count=count):
                palette = [f"#{i:06x}" for i in range(count)]
                self.assertIn(colours.json.dumps(palette), colours.build(self.png, palette))

    def test_reject_bad_inputs(self):
        with self.assertRaises(ValueError):
            colours.build(b"<html>", self.palette)
        for values in [["#abcdef", "#ABCDEF"], ["#abcdef"] * 3, self.palette[:2] + ["</script>"]]:
            with self.assertRaises(ValueError):
                colours.build(self.png, values)
