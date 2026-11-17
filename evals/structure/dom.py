"""A small static DOM + CSS reader, standard library only.

WHY HAND-ROLLED. The structure oracle must decide, from the saved HTML alone,
whether a defect is present. No browser, no layout engine: if a question cannot
be answered by parsing text, it is not planted (see PREREGISTERED.md, rejected
rules). This module is deliberately small and *conservative*:

* CSS cascade = `!important`, then specificity (ids/classes+attrs+pseudos/tags),
  then source order. No inheritance except where a caller asks for it, no
  shorthand expansion, no `calc()`, no custom properties. The generator emits
  CSS inside that subset and the oracle refuses a fixture it cannot decide.
* Rules inside `@media` carry their query text; `@keyframes` bodies are kept
  by name. Anything else at-ruled is skipped.
* Pseudo-classes are recorded, never evaluated: a rule whose subject has a
  pseudo only applies when the caller asks for that state.
"""

import re
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "source", "track", "wbr"}
RAW = {"script", "style"}


class Node:
    def __init__(self, tag, attrs, parent, line):
        self.tag, self.attrs, self.parent, self.line = tag, attrs, parent, line
        self.children, self.texts, self.raw, self.raw_line = [], [], "", line

    @property
    def classes(self):
        return (self.attrs.get("class") or "").split()

    def get(self, name, default=None):
        return self.attrs.get(name, default)

    def has(self, name):
        return name in self.attrs

    def walk(self):
        yield self
        for c in self.children:
            yield from c.walk()

    def ancestors(self):
        n = self.parent
        while n is not None:
            yield n
            n = n.parent

    def text(self):
        """Visible text of this subtree (script/style excluded), collapsed."""
        parts = [] if self.tag in RAW else list(self.texts)
        for c in self.children:
            if c.tag not in RAW:
                parts.append(c.text())
        return re.sub(r"\s+", " ", " ".join(parts)).strip()

    def next_element(self):
        if not self.parent:
            return None
        sib = self.parent.children
        i = sib.index(self)
        return sib[i + 1] if i + 1 < len(sib) else None


class _Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {}, None, 0)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, {k: (v if v is not None else "") for k, v in attrs},
                 self.cur, self.getpos()[0])
        self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.cur = self.cur.parent

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, data):
        if self.cur.tag in RAW:
            if not self.cur.raw:
                self.cur.raw_line = self.getpos()[0]
            self.cur.raw += data
        else:
            self.cur.texts.append(data)


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------

class Rule:
    __slots__ = ("selector", "decls", "media", "order", "comps", "spec")

    def __init__(self, selector, decls, media, order):
        self.selector, self.decls, self.media, self.order = selector, decls, media, order


def _block_end(text, i):
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return j
    return len(text) - 1


def parse_decls(body):
    out = {}
    for part in body.split(";"):
        if ":" not in part:
            continue
        prop, _, val = part.partition(":")
        val = val.strip()
        important = "!important" in val
        val = re.sub(r"\s*!important", "", val).strip()
        out[prop.strip().lower()] = (val, important)
    return out


def parse_css(text, media=None, rules=None, keyframes=None, counter=None):
    rules = [] if rules is None else rules
    keyframes = {} if keyframes is None else keyframes
    counter = [0] if counter is None else counter
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    i = 0
    while i < len(text):
        o = text.find("{", i)
        if o < 0:
            break
        prelude = text[i:o].strip()
        c = _block_end(text, o)
        body = text[o + 1:c]
        if prelude.startswith("@media"):
            parse_css(body, prelude[6:].strip().lower(), rules, keyframes, counter)
        elif prelude.startswith("@keyframes"):
            keyframes[prelude.split(None, 1)[1].strip()] = body
        elif not prelude.startswith("@"):
            decls = parse_decls(body)
            for sel in prelude.split(","):
                counter[0] += 1
                rules.append(Rule(" ".join(sel.split()), decls, media, counter[0]))
        i = c + 1
    return rules, keyframes


_COMPOUND = re.compile(r"(#[\w-]+|\.[\w-]+|\[[^\]]+\]|::?[\w-]+(?:\([^)]*\))?|[\w*-]+)")


def parse_selector(sel):
    """-> list of compounds, subject last. Combinators collapse to descendant."""
    out = []
    for tok in sel.replace(">", " ").replace("+", " ").replace("~", " ").split():
        c = {"tag": None, "ids": [], "classes": [], "attrs": [], "pseudos": []}
        for part in _COMPOUND.findall(tok):
            if part.startswith("#"):
                c["ids"].append(part[1:])
            elif part.startswith("."):
                c["classes"].append(part[1:])
            elif part.startswith("["):
                k, _, v = part[1:-1].partition("=")
                c["attrs"].append((k.strip(), v.strip().strip("\"'") if _ else None))
            elif part.startswith(":"):
                c["pseudos"].append(part.lstrip(":"))
            else:
                c["tag"] = None if part == "*" else part.lower()
        out.append(c)
    return out


def specificity(comps):
    a = sum(len(c["ids"]) for c in comps)
    b = sum(len(c["classes"]) + len(c["attrs"]) + len(c["pseudos"]) for c in comps)
    t = sum(1 for c in comps if c["tag"])
    return a * 100 + b * 10 + t


def _compound_matches(node, c):
    if c["tag"] and node.tag != c["tag"]:
        return False
    if any(i != node.get("id") for i in c["ids"]):
        return False
    if not set(c["classes"]) <= set(node.classes):
        return False
    for k, v in c["attrs"]:
        if not node.has(k) or (v is not None and node.get(k) != v):
            return False
    return True


def matches(node, comps):
    if not comps or not _compound_matches(node, comps[-1]):
        return False
    anc, idx = node.parent, len(comps) - 2
    while idx >= 0:
        while anc is not None and not _compound_matches(anc, comps[idx]):
            anc = anc.parent
        if anc is None:
            return False
        anc, idx = anc.parent, idx - 1
    return True


def _style_attr(node):
    return parse_decls(node.get("style", "")) if node.has("style") else {}


class Doc:
    def __init__(self, text):
        self.text = text
        p = _Parser()
        p.feed(text)
        self.root = p.root
        self.nodes = list(self.root.walk())[1:]
        css = "\n".join(n.raw for n in self.nodes if n.tag == "style")
        self.rules, self.keyframes = parse_css(css)
        for r in self.rules:
            r.comps = parse_selector(r.selector)
            r.spec = specificity(r.comps)
        self.scripts = [n for n in self.nodes if n.tag == "script"]

    def find(self, tag=None, **kw):
        return [n for n in self.nodes
                if (tag is None or n.tag == tag) and all(n.get(k.replace("_", "-")) == v for k, v in kw.items())]

    def rules_for(self, node, state=None, media=None):
        """Rules matching `node`. `state` selects rules whose subject carries
        exactly that pseudo (e.g. 'focus-visible'); None selects pseudo-free ones.
        `media`: None -> only unconditional rules; str -> rules whose query contains it."""
        out = []
        for r in self.rules:
            if (r.media is None) != (media is None):
                continue
            if media is not None and media not in (r.media or ""):
                continue
            pseudos = r.comps[-1]["pseudos"] if r.comps else []
            if (state is None and pseudos) or (state is not None and pseudos != [state]):
                continue
            if matches(node, r.comps):
                out.append(r)
        return out

    def value(self, node, prop, state=None, media=None):
        """Winning declared value of `prop`, or None. Inline style wins."""
        best, key = None, None
        if state is None and media is None and prop in _style_attr(node):
            return _style_attr(node)[prop][0]
        for r in self.rules_for(node, state, media):
            if prop in r.decls:
                val, imp = r.decls[prop]
                k = (imp, r.spec, r.order)
                if key is None or k >= key:
                    best, key = val, k
        return best

    def inherited(self, node, prop):
        n = node
        while n is not None and n.tag != "#root":
            v = self.value(n, prop)
            if v is not None:
                return v
            n = n.parent
        return None

    def function_body(self, name):
        for s in self.scripts:
            m = re.search(r"function\s+%s\s*\([^)]*\)\s*\{" % re.escape(name), s.raw)
            if m:
                return s.raw[m.end() - 1:_block_end(s.raw, m.end() - 1) + 1]
        return None


def px(value):
    m = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)px\s*", value or "")
    return float(m.group(1)) if m else None


def balanced(text, open_idx, o="(", c=")"):
    """Index of the bracket closing the one at `open_idx`."""
    depth = 0
    for j in range(open_idx, len(text)):
        if text[j] == o:
            depth += 1
        elif text[j] == c:
            depth -= 1
            if depth == 0:
                return j
    return len(text) - 1
