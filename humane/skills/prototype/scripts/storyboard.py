#!/usr/bin/env python3
"""Storyboard sketch helper for humane:prototype. Stdlib only.

  storyboard.py new OUT.html [--title "What the map could do"]
      Copy templates/storyboard.html to OUT.html with the Caveat handwriting
      font embedded as a data URI, so the file stays self-contained (no font
      request) and still looks hand-drawn. Refuses to overwrite.

  storyboard.py embed FILE.html
      (Re-)embed the font into an existing storyboard in place — use after
      editing a file that was created without it, or to refresh the font.

The font is Caveat (SIL Open Font License 1.1, assets/Caveat-OFL.txt), subset
to Latin + Cyrillic, weights 400–700. Without the embed the template falls
back to the system handwriting stack, which works but looks different.
"""
import argparse
import base64
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
TEMPLATE = HERE / "templates" / "storyboard.html"
FONT = HERE / "assets" / "caveat-latin-cyr.woff2"
MARK = re.compile(r"/\*@font-embed\*/.*?/\*@end-font-embed\*/", re.S)


def font_face() -> str:
    data = base64.b64encode(FONT.read_bytes()).decode("ascii")
    return (
        "/*@font-embed*/@font-face{font-family:Caveat;font-weight:400 700;font-display:block;"
        f"src:url(data:font/woff2;base64,{data}) format('woff2')}}/*@end-font-embed*/"
    )


def embed(html: str) -> str:
    if not MARK.search(html):
        sys.exit("no /*@font-embed*/ … /*@end-font-embed*/ marker in the file's <style>")
    return MARK.sub(lambda _: font_face(), html, count=1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new", help="create a storyboard from the template")
    n.add_argument("out")
    n.add_argument("--title", help="replaces the REPLACE placeholders in <title> and <h1>")
    e = sub.add_parser("embed", help="embed the font into an existing storyboard")
    e.add_argument("file")
    args = ap.parse_args()

    if args.cmd == "new":
        out = Path(args.out)
        if out.exists():
            sys.exit(f"{out} exists; refusing to overwrite")
        html = embed(TEMPLATE.read_text(encoding="utf-8"))
        if args.title:
            html = html.replace("Storyboard — REPLACE", args.title, 1)
            html = html.replace("REPLACE: what the thing could do", args.title, 1)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
        print(f"wrote {out} ({out.stat().st_size // 1024} KB, font embedded)")
    else:
        path = Path(args.file)
        path.write_text(embed(path.read_text(encoding="utf-8")), encoding="utf-8")
        print(f"embedded font into {path}")


if __name__ == "__main__":
    main()
