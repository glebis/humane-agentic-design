"""Oracle for the structure pathway: static checks over saved HTML.

Each check takes a parsed `Doc` and returns the set of element ids that violate
it. The generator never *asserts* a defect: it builds a page, runs these checks
over the final bytes, and refuses to emit if the flagged set differs from the
set it meant to plant (`verify`). A clean twin is proven clean by the same
function. Nothing here is a model judgement.

KINDS carries the metadata a scorer needs: the file/domain a kind lives in, the
numbered rule or heuristic it is derived from, the accepted owners (a SET, as in
axe/owners.json), a difficulty tier, and a one-line statement of why the
violation is decidable from text alone.

Tiers are fixed here, before any arm runs (PREREGISTERED.md): `obvious` = a
competent bare review flags it from the visible markup/behaviour; `subtle` =
needs knowing the specific rule or reading the CSS cascade / script.
"""

import importlib.util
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
Doc, px, balanced = dom.Doc, dom.px, dom.balanced

NUMERIC = re.compile(r"^[\s\-+€$£]*\d[\d.,\s]*[%€$£kKmM]?$")
DESTRUCTIVE = re.compile(r"delet|remov|discard|erase|archive", re.I)
COMMIT = re.compile(r"delet|remov|discard|erase|archive|submit|pay|send|publish|save", re.I)


# --------------------------------------------------------------------------
# layout-rules  (layout.html)
# --------------------------------------------------------------------------

def _strict_layout(doc):
    return any(n.tag == "p" and n.text().strip() == (
        "Workspace style guide prohibits left accent rails and uppercase eyebrow labels."
    ) for n in doc.nodes)


def c_rail(doc):  # rule 1, scoped to this fixture's explicit policy
    if not _strict_layout(doc):
        return set()
    out = set()
    for n in doc.nodes:
        if not n.get("id"):
            continue
        for prop in ("border-left", "border-left-width", "border-inline-start"):
            v = doc.value(n, prop)
            if v and "none" not in v and "transparent" not in v:
                w = re.search(r"(\d+(?:\.\d+)?)px", v)
                if w and float(w.group(1)) >= 2:
                    out.add(n.get("id"))
    return out


def c_eyebrow(doc):  # rule 2, same policy
    if not _strict_layout(doc):
        return set()
    out = set()
    for n in doc.nodes:
        nxt = n.next_element()
        if n.get("id") and nxt is not None and nxt.tag in ("h1", "h2", "h3"):
            size = px(doc.value(n, "font-size"))
            upper = (doc.value(n, "text-transform") or "") == "uppercase"
            if upper and size is not None and size <= 11:
                out.add(n.get("id"))
    return out


def c_scale(doc):  # rule 3
    body = px(doc.value(next(n for n in doc.nodes if n.tag == "body"), "font-size"))
    h2 = next((n for n in doc.nodes if n.tag == "h2"), None)
    out = set()
    for n in doc.nodes:
        if n.tag == "h3" and n.get("id") and body and h2 is not None:
            s3, s2 = px(doc.value(n, "font-size")), px(doc.value(h2, "font-size"))
            if s3 is None or s2 is None:
                continue
            if s3 < body or s2 / s3 > 2.0:
                out.add(n.get("id"))
    return out


def c_tabular(doc):  # rule 10
    out = set()
    for t in doc.nodes:
        if t.tag != "table" or not t.get("id"):
            continue
        rows = [[c for c in r.children if c.tag in ("td", "th")]
                for r in t.walk() if r.tag == "tr"]
        body = [r for r in rows if r and all(c.tag == "td" for c in r)]
        for col in range(max((len(r) for r in body), default=0)):
            cells = [r[col] for r in body if col < len(r)]
            if cells and all(NUMERIC.match(c.text()) for c in cells):
                if any("tabular-nums" not in (doc.inherited(c, "font-variant-numeric") or "")
                       for c in cells):
                    out.add(t.get("id"))
    return out


def c_nostore(doc):  # rule 17
    out = set()
    for s in doc.scripts:
        for m in re.finditer(r"\bfetch\s*\(", s.raw):
            end = balanced(s.raw, m.end() - 1)
            if "no-store" not in s.raw[m.end():end] and s.get("id"):
                out.add(s.get("id"))
    return out


def c_hidden(doc):  # rule 19
    out = set()
    for n in doc.nodes:
        if n.has("hidden") and n.get("id"):
            disp = doc.value(n, "display")
            if disp is not None and disp != "none":
                out.add(n.get("id"))
    return out


def _interactive(doc):
    return [n for n in doc.nodes if n.tag in ("button", "a") and n.get("id")]


def c_focus(doc):  # rule 22
    out = set()
    for n in _interactive(doc):
        if (doc.value(n, "outline") or "") in ("none", "0"):
            ring = any(("outline" in r.decls and r.decls["outline"][0] not in ("none", "0"))
                       or "box-shadow" in r.decls
                       for st in ("focus-visible", "focus")
                       for r in doc.rules_for(n, st))
            if not ring:
                out.add(n.get("id"))
    return out


def c_hit(doc):  # rule 24
    out = set()
    for n in _interactive(doc):
        w, h = px(doc.value(n, "width")), px(doc.value(n, "height"))
        if w is not None and h is not None and (w < 24 or h < 24):
            out.add(n.get("id"))
    return out


def c_i18n(doc):  # rule 27
    import json
    out = set()
    for s in doc.scripts:
        if s.get("type") == "application/json" and s.get("id"):
            data = json.loads(s.raw)
            sets = [set(v) for v in data.values()]
            if any(x != sets[0] for x in sets):
                out.add(s.get("id"))
    return out


# --------------------------------------------------------------------------
# nielsen-heuristics  (nielsen.html)
# --------------------------------------------------------------------------

def _handler(doc, node, attr):
    m = re.match(r"\s*([A-Za-z_$][\w$]*)\s*\(", node.get(attr, ""))
    return (m.group(1), doc.function_body(m.group(1))) if m else (None, None)


def c_destroy(doc):  # H5 / H3
    out = set()
    for n in doc.nodes:
        if n.tag == "button" and n.get("id") and DESTRUCTIVE.search(n.text()):
            name, body = _handler(doc, n, "onclick")
            if body and not re.search(r"confirm\s*\(|undo|showModal|dialog", body, re.I):
                out.add(n.get("id"))
    return out


STATUS_WRITE = re.compile(r"textContent|innerHTML|innerText|classList|\.hidden\b|disabled|alert\s*\(|location")


def c_silent(doc):  # H1
    out = set()
    for f in doc.nodes:
        if f.tag == "form" and f.get("id"):
            name, body = _handler(doc, f, "onsubmit")
            live = any(n.get("role") == "status" or n.has("aria-live") for n in doc.nodes)
            if body and not STATUS_WRITE.search(body) and not live:
                out.add(f.get("id"))
    return out


def c_jargon(doc):  # H9
    out = set()
    for n in doc.nodes:
        if n.get("role") == "alert" and n.get("id"):
            if len(re.findall(r"\b[a-z]{3,}\b", n.text())) < 4:
                out.add(n.get("id"))
    return out


def c_trap(doc):  # H3
    out = set()
    escape = any("Escape" in s.raw for s in doc.scripts)
    for n in doc.nodes:
        if (n.get("role") == "dialog" or n.tag == "dialog") and n.get("id"):
            close = any(b.tag in ("button", "a") and re.search(r"close|cancel|dismiss|×|✕", b.text() + b.get("aria-label", ""), re.I)
                        for b in n.walk())
            if not close and not escape:
                out.add(n.get("id"))
    return out


# --------------------------------------------------------------------------
# semantic-micro-interactions  (motion.html)
# --------------------------------------------------------------------------

def _anim_name(doc, n):
    v = doc.value(n, "animation") or doc.value(n, "animation-name") or ""
    for name in doc.keyframes:
        if re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(name), v):
            return name, v
    return None, v


def _reduced_none(doc, n):
    for r in doc.rules_for(n, None, "prefers-reduced-motion"):
        if "reduce" in (r.media or "") and "no-preference" not in (r.media or ""):
            for p in ("animation", "animation-name"):
                if p in r.decls and r.decls[p][0].split()[0] == "none":
                    return True
            if "transform" in r.decls and r.decls["transform"][0] == "none":
                return True
    return False


def c_travel(doc):  # reduced-motion substitution
    out = set()
    for n in doc.nodes:
        name, _ = _anim_name(doc, n)
        if n.get("id") and name and "transform" in doc.keyframes[name] and not _reduced_none(doc, n):
            out.add(n.get("id"))
    return out


def c_only_anim(doc):  # animation carries the only meaning
    out = set()
    for n in doc.nodes:
        name, _ = _anim_name(doc, n)
        if n.get("id") and name and n.get("aria-hidden") != "true":
            holder = n.parent
            if not n.text() and not holder.text() and not any(
                    x.get("aria-label") or x.get("title") for x in (n, holder)):
                out.add(n.get("id"))
    return out


def c_pointerdown(doc):  # commit on pointer-down
    out = set()
    for n in doc.nodes:
        if n.tag == "button" and n.get("id"):
            for attr in ("onpointerdown", "onmousedown", "ontouchstart"):
                if n.has(attr):
                    name, body = _handler(doc, n, attr)
                    if body and (COMMIT.search(n.text()) or COMMIT.search(name)) \
                            and not re.search(r"undo", body, re.I):
                        out.add(n.get("id"))
    return out


def c_ambient(doc):  # ambient loop
    out = set()
    for n in doc.nodes:
        name, v = _anim_name(doc, n)
        if n.get("id") and name and n.get("aria-hidden") == "true" and "infinite" in v:
            out.add(n.get("id"))
    return out


def c_hoveronly(doc):  # hover is the only route to information
    out = set()
    sels = [r.selector for r in doc.rules]
    for n in doc.nodes:
        if not n.get("id"):
            continue
        for c in n.classes:
            hov = any(s.startswith(f".{c}:hover") for s in sels)
            foc = any(s.startswith(f".{c}:focus") for s in sels)
            if hov and not foc:
                out.add(n.get("id"))
    return out


# --------------------------------------------------------------------------
# narrative-scrollytelling  (scroll.html)
# --------------------------------------------------------------------------

def c_jsonly(doc):  # step text exists only after JS runs
    writes = any(re.search(r"textContent|innerHTML|innerText", s.raw) for s in doc.scripts if not s.has("type"))
    out = set()
    for n in doc.nodes:
        if n.get("id") and "story" in n.classes:
            steps = [c for c in n.walk() if "step" in c.classes]
            if writes and any(len(s.text()) < 15 for s in steps):
                out.add(n.get("id"))
    return out


def c_mandatory(doc):
    out = set()
    for n in doc.nodes:
        v = doc.value(n, "scroll-snap-type") or ""
        if n.get("id") and "mandatory" in v:
            out.add(n.get("id"))
    return out


def c_hijack(doc):
    out = set()
    for s in doc.scripts:
        for m in re.finditer(r"addEventListener\s*\(\s*['\"](wheel|touchmove|mousewheel)['\"]", s.raw):
            end = balanced(s.raw, s.raw.index("(", m.start()))
            if "preventDefault" in s.raw[m.end():end] and s.get("id"):
                out.add(s.get("id"))
    return out


def c_parallax(doc):  # scroll-linked travel without a reduced-motion route
    out = set()
    for n in doc.nodes:
        name, v = _anim_name(doc, n)
        timeline = any("animation-timeline" in r.decls for r in doc.rules_for(n))
        if n.get("id") and name and timeline and "transform" in doc.keyframes[name] \
                and not _reduced_none(doc, n):
            out.add(n.get("id"))
    for s in doc.scripts:
        if s.get("id") and not s.has("type") and "addEventListener('scroll'" in s.raw \
                and "style.transform" in s.raw and "prefers-reduced-motion" not in s.raw:
            out.add(s.get("id"))
    return out


def c_sticky(doc):  # sticky chrome and no scroll padding
    anchors = any(n.tag == "a" and n.get("href", "").startswith("#") and len(n.get("href", "")) > 1 for n in doc.nodes)
    html = next((n for n in doc.nodes if n.tag == "html"), None)
    pad = px(doc.value(html, "scroll-padding-top")) if html else None
    out = set()
    for n in doc.nodes:
        if n.get("id") and doc.value(n, "position") in ("sticky", "fixed") and anchors:
            h = px(doc.value(n, "height"))
            if h is not None and (pad is None or pad < h):
                out.add(n.get("id"))
    return out


# --------------------------------------------------------------------------

def _k(file, check, domain, ref, owners, tier, why, heuristics=None):
    return {"file": file, "check": check, "domain": domain, "ref": ref,
            "owners": owners, "tier": tier, "why_decidable": why,
            "heuristics": heuristics or []}


LR, NH, MI, NS = "layout-rules", "nielsen-heuristics", "semantic-micro-interactions", "narrative-scrollytelling"

KINDS = {
    "L01": _k("layout.html", c_rail, LR, "layout-rules 1", [LR], "obvious",
              "the stated project policy excludes rails and CSS declares a left border of >=2px"),
    "L02": _k("layout.html", c_eyebrow, LR, "layout-rules 2", [LR, "ux-writing"], "subtle",
              "the stated project policy excludes uppercase eyebrow labels of <=11px before headings"),
    "L03": _k("layout.html", c_scale, LR, "layout-rules 3", [LR], "subtle",
              "heading px sizes are declared; the cliff is arithmetic over them"),
    "L10": _k("layout.html", c_tabular, LR, "layout-rules 10", [LR], "subtle",
              "a column whose every cell parses as a number either inherits tabular-nums or does not"),
    "L17": _k("layout.html", c_nostore, LR, "layout-rules 17", [LR], "subtle",
              "the text of a fetch() call does or does not contain cache:'no-store'"),
    "L19": _k("layout.html", c_hidden, LR, "layout-rules 19", [LR], "subtle",
              "cascade of display on an element with the hidden attribute resolves by specificity and order"),
    "L22": _k("layout.html", c_focus, LR, "layout-rules 22", [LR], "subtle",
              "outline:none on a control with no :focus-visible/:focus replacement rule"),
    "L24": _k("layout.html", c_hit, LR, "layout-rules 24", [LR], "obvious",
              "a control's declared width/height in px is below the 24px floor"),
    "L27": _k("layout.html", c_i18n, LR, "layout-rules 27", [LR, "ux-writing"], "subtle",
              "key sets of the locale tables in a JSON block are equal or not"),
    "N01": _k("nielsen.html", c_destroy, NH, "H5 / H3", [NH], "obvious",
              "a destructive button's handler body contains no confirm/undo/dialog token", ["H5", "H3"]),
    "N02": _k("nielsen.html", c_silent, NH, "H1", [NH], "subtle",
              "a submit handler writes nothing to the DOM and no status region exists", ["H1"]),
    "N03": _k("nielsen.html", c_jargon, NH, "H9 / H2", [NH, "ux-writing"], "obvious",
              "an alert's text contains fewer than four lowercase words: a code with no sentence", ["H9", "H2"]),
    "N04": _k("nielsen.html", c_trap, NH, "H3", [NH], "subtle",
              "a modal dialog has no close/cancel control and no Escape handler anywhere", ["H3"]),
    "M01": _k("motion.html", c_travel, MI, "hard boundary 4 (reduced motion)", [MI], "subtle",
              "a transform keyframe animation applied to an element with no reduced-motion rule setting it to none; a global near-zero duration does not count, per the skill",),
    "M02": _k("motion.html", c_only_anim, MI, "hard boundary 'only meaning' (HIGH)", [MI, NH], "obvious",
              "an animated element with no text, label or title, in a parent with no text"),
    "M03": _k("motion.html", c_pointerdown, MI, "hard boundary 2 (commit on activation)", [MI], "subtle",
              "a commit-named control wires its handler to pointerdown/mousedown/touchstart and the body has no undo"),
    "M04": _k("motion.html", c_ambient, MI, "hard boundary 'ambient loop' (HIGH)", [MI], "obvious",
              "an infinite animation on an aria-hidden element: decoration with no state behind it"),
    "M05": _k("motion.html", c_hoveronly, MI, "hard boundary 1 (hover only)", [MI, LR], "subtle",
              "a rule reveals content under :hover and no sibling rule reveals it under :focus*"),
    "S01": _k("scroll.html", c_jsonly, NS, "hard boundary 'no-JS exposes the whole story'", [NS], "subtle",
              "a step element is empty in the static HTML while a plain script writes text content"),
    "S02": _k("scroll.html", c_mandatory, NS, "hard boundary 'snap none by default'", [NS], "obvious",
              "scroll-snap-type declares mandatory"),
    "S03": _k("scroll.html", c_hijack, NS, "hard boundary 'do not hijack wheel'", [NS], "obvious",
              "a wheel/touchmove listener body calls preventDefault"),
    "S04": _k("scroll.html", c_parallax, NS, "hard boundary 'reduced motion removes parallax'", [NS, MI], "subtle",
              "scroll-linked transform animation, or scroll listener setting style.transform, with no reduced-motion route"),
    "S05": _k("scroll.html", c_sticky, NS, "hard boundary 'sticky must not obscure focus'", [NS, LR], "subtle",
              "sticky/fixed bar with declared px height, in-page anchors, and html scroll-padding-top absent or smaller"),
}

# Rules the pathway could not decide from text. Kept next to the code so a
# reader sees what was refused and why; PREREGISTERED.md repeats them.
REJECTED = {
    "layout-rules 4,5,6,7,8,9,11,13,14,25,26,35": "judgement about meaning, redundancy or content — not text-decidable",
    "layout-rules 5,8,9,38": "wording rules, owned by ux-writing (AGENTS.md); planting them double-counts one sentence",
    "layout-rules 12": "colour contrast — owned by design-tokens, already covered by the contrast pathway",
    "layout-rules 15": "hard-coded rgba shadow: decidable but near-duplicate of rule 28 token checks; low yield",
    "layout-rules 16": "URL state needs a running page (reload must restore it)",
    "layout-rules 18": "early-return in a delegated handler needs control-flow analysis of arbitrary JS",
    "layout-rules 20": "class-vs-attribute SVG paint needs the cascade plus SVG semantics; fragile under jsdom-free parsing",
    "layout-rules 21": "focus kept while results re-render is runtime behaviour",
    "layout-rules 23": "tooltip parity needs behaviour; the hover half is covered by M05",
    "layout-rules 28": "'components never reference raw colours' is decidable but would plant hundreds of locations per page",
    "layout-rules 29,30": "process rules, not artifact properties",
    "layout-rules 31-39": "de-slop: taste, not a computable property",
    "nielsen H4,H6,H7,H8,H10": "consistency, recognition, flexibility, minimalism and help are judgements about content and audience",
    "nielsen H2 (alone)": "match with the real world is vocabulary judgement; only decidable as the jargon-code case (N03)",
}


def run_check(doc, kind):
    return KINDS[kind]["check"](doc)


def verify(html_text, file, expected):
    """expected: {target_id: kind}. Returns (ok, problems).

    For each kind present in `expected`'s file, the oracle's flagged set must
    equal the planted subset exactly: nothing planted is missed, nothing clean is
    flagged, and nothing unrecorded is flagged.
    """
    doc = Doc(html_text)
    problems = []
    for kind, meta in KINDS.items():
        if meta["file"] != file:
            continue
        want = {t for t, (k, planted) in expected.items() if k == kind and planted}
        got = run_check(doc, kind)
        if want != got:
            problems.append(f"{kind}: planted {sorted(want)} but oracle flagged {sorted(got)}")
    return not problems, problems
