"""Build a self-contained colour study from a local PNG."""
import argparse
import base64
import json
from pathlib import Path
import re


def build(image, colours=()):
    if not image.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Supply a PNG")
    if not all(re.fullmatch(r"#[a-fA-F0-9]{6}", c) for c in colours):
        raise ValueError("Supply #RRGGBB colours")
    if len(set(c.lower() for c in colours)) != len(colours):
        raise ValueError("Choose distinct colours")
    template = Path(__file__).resolve().parents[1] / "assets/colours.html"
    return template.read_text(encoding="utf-8").replace(
        "__PALETTE__", json.dumps(colours)
    ).replace("__PNG__", base64.b64encode(image).decode("ascii"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("colours", nargs="*", metavar="HEX")
    args = parser.parse_args()
    html = build(args.image.read_bytes(), args.colours)
    with args.output.open("x", encoding="utf-8") as file:
        file.write(html)
