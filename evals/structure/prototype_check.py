"""Static checker for a `humane:prototype` HTML file (rungs 2 and 3).

    python3 prototype_check.py FILE [FILE ...] [--json]      exit 0 only if all pass

Not a fixture and not a judgement: the self-containment contract in
`humane/skills/prototype/SKILL.md` (Output) restated as three text-decidable
predicates, for scoring prototypes a model produced in either arm.

  external_requests  nothing is fetched from the network: no http(s):// or
                     protocol-relative URL in src, srcset, poster, a stylesheet
                     <link href>, <form action>, `@import`, `url(...)`, or a
                     fetch/XMLHttpRequest/WebSocket/import() call in a script.
                     Plain <a href="https://..."> is NOT a request - it is
                     reported under `external_links` and does not fail the file.
  notes_block        ONE visible element holds all three fields the skill
                     requires: the question, the job, and "what is fake".
                     Visible = no `hidden` attribute, no inline display:none,
                     not inside <script>/<style>/<template>.
  one_question       the question field contains exactly one sentence and it is
                     a question: one `?`, at the end.

Rung 1 (ASCII) is a paragraph, not an HTML file, and is out of scope here.
"""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _sibling(name):
    key = f"structure_{name}"
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, HERE / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


dom = _sibling("dom")

EXTERNAL = re.compile(r"""(?:https?:)?//[^\s'")>]+""", re.I)
URL_SCHEME = re.compile(r"^\s*(?:https?:)?//", re.I)
CSS_URL = re.compile(r"""url\(\s*['"]?\s*((?:https?:)?//[^'")\s]+)""", re.I)
CSS_IMPORT = re.compile(r"""@import\s+(?:url\(\s*)?['"]?\s*((?:https?:)?//[^'")\s;]+)""", re.I)
JS_CALL = re.compile(r"""(?:fetch\s*\(|XMLHttpRequest|WebSocket\s*\(|EventSource\s*\(|import\s*\(|\.open\s*\(\s*['"][A-Z]+['"]\s*,|sendBeacon\s*\()[^;]{0,200}?['"`]((?:https?:)?//[^'"`\s]+)""", re.I)
LABEL = {"question": re.compile(r"\b(?:the\s+)?question\b\s*[:\u2014-]?", re.I),
         "job": re.compile(r"\b(?:the\s+)?job\b\s*[:\u2014-]?", re.I),
         "fake": re.compile(r"\bwhat\s+is\s+fake\b\s*[:\u2014-]?", re.I)}


def _external_requests(doc):
    found = []
    for n in doc.nodes:
        for attr in ("src", "poster", "data", "action", "formaction"):
            if URL_SCHEME.match(n.get(attr, "")):
                found.append(f"{n.tag}[{attr}]={n.get(attr)}")
        if URL_SCHEME.match(n.get("srcset", "")) or re.search(r",\s*(?:https?:)?//", n.get("srcset", "")):
            found.append(f"{n.tag}[srcset]")
        if n.tag == "link" and URL_SCHEME.match(n.get("href", "")):
            found.append(f"link[href]={n.get('href')}")
        if n.has("style"):
            found += [f"style url({u})" for u in CSS_URL.findall(n.get("style"))]
        if n.tag == "style":
            found += [f"@import {u}" for u in CSS_IMPORT.findall(n.raw)]
            found += [f"css url({u})" for u in CSS_URL.findall(n.raw)]
        if n.tag == "script" and n.get("type", "") not in ("application/json", "application/ld+json"):
            found += [f"script call {u}" for u in JS_CALL.findall(n.raw)]
    return found


def _hidden(node):
    for a in [node, *node.ancestors()]:
        if a.has("hidden") or a.tag in ("script", "style", "template"):
            return True
        if re.search(r"display\s*:\s*none", a.get("style", ""), re.I):
            return True
    return False


def _fields(text):
    """Split a block's text at its three labels. -> {field: text} or None."""
    pos = {}
    for k, rx in LABEL.items():
        m = rx.search(text)
        if m:
            pos[k] = (m.start(), m.end())
    if len(pos) < 3:
        return None
    order = sorted(pos.items(), key=lambda kv: kv[1][0])
    out = {}
    for i, (k, (s, e)) in enumerate(order):
        end = order[i + 1][1][0] if i + 1 < len(order) else len(text)
        out[k] = text[e:end].strip(" \t:\u2014-")
    return out


def _notes(doc):
    """The innermost visible element whose own text carries all three labels."""
    best = None
    for n in doc.nodes:
        if n.tag in ("script", "style", "template", "html", "body", "head") or _hidden(n):
            continue
        f = _fields(n.text())
        if f is not None:
            depth = len(list(n.ancestors()))
            if best is None or depth > best[0]:
                best = (depth, n, f)
    return best


def check_html(text):
    doc = dom.Doc(text)
    ext = _external_requests(doc)
    links = [n.get("href") for n in doc.nodes if n.tag == "a" and URL_SCHEME.match(n.get("href", ""))]
    notes = _notes(doc)
    q = notes[2]["question"] if notes else ""
    one_q = bool(q) and q.count("?") == 1 and q.rstrip().endswith("?") and not re.search(r"[.!]\s+\S", q.rstrip("?"))
    checks = {
        "external_requests": {"pass": not ext, "found": ext, "external_links": links},
        "notes_block": {"pass": notes is not None,
                        "element": (f"<{notes[1].tag}> line {notes[1].line}" if notes else None),
                        "fields": sorted(notes[2]) if notes else []},
        "one_question": {"pass": one_q, "question": q},
    }
    return {"pass": all(c["pass"] for c in checks.values()), "checks": checks}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    results = {f: check_html(Path(f).read_text(encoding="utf-8")) for f in a.files}
    if a.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        for f, r in results.items():
            print(f"{'PASS' if r['pass'] else 'FAIL'}  {f}")
            for k, c in r["checks"].items():
                if not c["pass"]:
                    print(f"  - {k}: {c.get('found') or c.get('question') or 'missing'}")
    return 0 if all(r["pass"] for r in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
