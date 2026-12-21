"""Build a self-contained HTML contact sheet of local PNG screenshots."""
import argparse
import base64
import html
from pathlib import Path
import struct


def row(path):
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n") or len(data) < 24:
        raise ValueError(f"Expected a PNG screenshot: {path}")
    w, h = struct.unpack(">II", data[16:24])
    if not w or not h:
        raise ValueError("Invalid image dimensions")
    radius = max(1, min(w, h) * min(320/w, 235/h) * .025)
    image = base64.b64encode(data).decode("ascii")
    panels = []
    for label, style in (("Original", ""), ("Strong blur", f"filter:blur({radius:.2f}px)"),
                         ("Grayscale", "filter:grayscale(1)"), ("Thumbnail", "max-width:160px;max-height:160px")):
        panels.append(f'<figure><figcaption>{label}</figcaption><img alt="{label}" '
                      f'style="{style}" src="data:image/png;base64,{image}"></figure>')
    return f'<h2>{html.escape(path.name)}</h2><section>{"".join(panels)}</section>'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="+", type=Path)
    parser.add_argument("-o", "--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.suffix.lower() != ".html" or len(args.images) > 8:
        parser.error("Choose a new .html file and up to eight PNG screenshots")
    body = "".join(row(path) for path in args.images)
    with args.output.open("x", encoding="utf-8") as out:
        out.write("""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Layout checks</title>
<style>body{font:16px system-ui;background:#eeeae3;color:#19202b;margin:1rem}
section{display:flex;flex-wrap:wrap;gap:12px}figure{margin:0;width:min(320px,100%);overflow:hidden}
img{display:block;max-width:100%;max-height:235px;margin:12px auto}h2{overflow-wrap:anywhere}</style>
<h1>Layout checks</h1><p>These views show changes in detail and tone. They cannot predict attention.</p>""")
        out.write(body + "</html>")


if __name__ == "__main__":
    main()
