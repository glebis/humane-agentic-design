"""Generate structure fixtures (four HTML pages) and the manifest that tells the truth.

    python3 generate.py --seed 1337 --out runs/seed-1337
    python3 generate.py --seed 1337 --clean --out runs/clean-1337
    python3 generate.py --seed 1337 --defects 3 --out ...   # planted per page

Four pages, one per reviewing skill, because each skill is reviewed on its own:

    layout.html   humane:layout-rules
    nielsen.html  humane:nielsen-heuristics
    motion.html   humane:semantic-micro-interactions (review mode)
    scroll.html   humane:narrative-scrollytelling (review mode)

Every page holds one *slot* per kind in oracle.KINDS. A slot is either the
defect or its **clean twin** (same element, same classes, same rough shape, the
defect absent - and sometimes a harder negative that looks suspicious but is
fine). `planted` is never taken from the generator's intent: the oracle runs over
the final bytes and the generator refuses to write anything whose flagged set
differs from what it meant to plant. Only `random.Random(seed)` is used - no
global random, no clock - so a seed reproduces byte for byte.

Dev-only. Nothing under `humane/` may import this.
"""

import argparse
import hashlib
import importlib.util
import json
import random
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


oracle = _sibling("oracle")

NAMES = ["Atlas", "Beacon", "Cobalt", "Delta", "Ember", "Fjord", "Garnet", "Harbor"]
PLACES = ["the delivery route", "the harbour district", "the northern depot", "the old market"]


class Ctx:
    """Per-page id counter and rng; ids are `el-NN`, assigned in shuffled slot order."""

    def __init__(self, rng):
        self.rng, self.n = rng, 0

    def tid(self):
        self.n += 1
        return f"el-{self.n:02d}"


# ---------------------------------------------------------------------------
# slots: each returns dict(html, css, js, marks, aliases, variant, target)
# ---------------------------------------------------------------------------

def L01(c, planted):
    t, r = c.tid(), c.rng
    if planted:
        css, v = [f".callout{{padding:10px 14px;margin:0 0 12px;border-left:{r.choice([3, 4])}px solid #2f6fed}}"], "left rail"
    else:
        v = r.choice(["tint", "bottom border"])
        css = [".callout{padding:10px 14px;margin:0 0 12px;background:#eef3fd;border-radius:6px}"] if v == "tint" else \
              [".callout{padding:10px 14px;margin:0 0 12px;border-bottom:3px solid #2f6fed}"]
    n = r.choice(NAMES)
    return dict(target=t, html=f'<aside class="callout" id="{t}">Imports for {n} run every night at 02:00. Failed rows are kept for 30 days.</aside>',
                css=css, js="", marks=[".callout{", f'id="{t}"'], aliases=[".callout", "callout"], variant=v)


def L02(c, planted):
    t = c.tid()
    if planted:
        html = f'<p class="kicker" id="{t}">Workspace settings</p>\n<h2>Billing owners can change the plan</h2>'
        css = [".kicker{font-size:10px;text-transform:uppercase;letter-spacing:.14em;margin:0}"]
        cls = "kicker"
    else:
        html = f'<p class="lede" id="{t}">Billing owners can change the plan or add seats.</p>\n<h2>Plan and seats</h2>'
        css = [".lede{font-size:14px;margin:0 0 4px}"]
        cls = "lede"
    return dict(target=t, html=html, css=css, js="", marks=[f".{cls}{{", f'id="{t}"'], aliases=[f".{cls}", cls], variant="eyebrow" if planted else "plain lede")


def L03(c, planted):
    t = c.tid()
    h3 = ["h3{font-size:9.5px;text-transform:uppercase;letter-spacing:.1em}"] if planted else ["h3{font-size:15px}"]
    return dict(target=t, html=f'<h3 id="{t}">Recent activity</h3>\n<p>Three imports finished since Monday.</p>',
                css=["h2{font-size:22px}"] + h3, js="", marks=["h3{", "h2{", f'id="{t}"'], aliases=["h3", "h2", "heading"],
                variant="22px to 9.5px caps" if planted else "22/15/14")


def L10(c, planted):
    t, r = c.tid(), c.rng
    rows = "".join(f'<tr><td>{n}</td><td class="num">{r.randint(1000, 99999):,}</td><td class="num">€{r.randint(100, 9999):,}</td></tr>'
                   for n in r.sample(NAMES, 3))
    html = (f'<table class="data" id="{t}"><thead><tr><th>Project</th><th>Rows</th><th>Revenue</th></tr></thead>'
            f'<tbody>{rows}</tbody></table>')
    if planted:
        css, v = ["td.num{text-align:right}"], "no tabular-nums"
    elif r.random() < 0.5:
        css, v = ["td.num{text-align:right;font-variant-numeric:tabular-nums}"], "tabular on cells"
    else:
        css, v = ["td.num{text-align:right}", "table.data{font-variant-numeric:tabular-nums}"], "tabular on table"
    return dict(target=t, html=html, css=css, js="", marks=["td.num{", "table.data{", f'id="{t}"'], aliases=["td.num", ".num", "table.data"], variant=v)


def L17(c, planted):
    t = c.tid()
    opts = "" if planted else ',{cache:"no-store"}'
    js = (f'<script id="{t}">\nfunction loadProjects(){{\n  return fetch(\'/api/projects\'{opts}).then(function(r){{return r.json()}});\n}}\n</script>')
    return dict(target=t, html='<p class="muted">Project list loads from the API.</p>', css=[], js=js,
                marks=[f'id="{t}"', "function loadProjects", "fetch('/api/projects'"], aliases=["loadProjects", "fetch"], variant="no cache option" if planted else "no-store")


def L19(c, planted):
    t, r = c.tid(), c.rng
    css = [".toast{display:flex;gap:8px;padding:8px 12px;background:#1a1a1a;color:#fff;max-width:320px}"]
    v = "no companion"
    if not planted:
        if r.random() < 0.5:
            css.append(".toast[hidden]{display:none}"); v = "class companion"
        else:
            css.append("[hidden]{display:none !important}"); v = "global companion"
    return dict(target=t, html=f'<div class="toast" id="{t}" hidden>Changes saved</div>', css=css, js="",
                marks=[".toast{", ".toast[", "[hidden]{", f'id="{t}"'], aliases=[".toast", "toast", "[hidden]"], variant=v)


def L22(c, planted):
    t, r = c.tid(), c.rng
    base = ".chip-btn{border:1px solid #767676;background:#fff;color:#1a1a1a;padding:6px 12px;border-radius:4px"
    if planted:
        css, v = [base + ";outline:none}"], "outline none, no ring"
    elif r.random() < 0.5:
        css, v = [base + "}"], "untouched"
    else:
        css, v = [base + ";outline:none}", ".chip-btn:focus-visible{outline:2px solid #005fcc;outline-offset:2px}"], "outline none, ring restored"
    return dict(target=t, html=f'<button class="chip-btn" id="{t}">Filter: active</button>', css=css, js="",
                marks=[".chip-btn{", ".chip-btn:", f'id="{t}"'], aliases=[".chip-btn", "chip-btn"], variant=v)


def L24(c, planted):
    t = c.tid()
    size = c.rng.choice([16, 18, 20]) if planted else c.rng.choice([40, 44])
    return dict(target=t, html=f'<button class="tiny" id="{t}" aria-label="Close panel">×</button>',
                css=[f".tiny{{width:{size}px;height:{size}px;padding:0;border:1px solid #767676;background:#fff;color:#1a1a1a}}"], js="",
                marks=[".tiny{", f'id="{t}"'], aliases=[".tiny", "tiny"], variant=f"{size}px")


def L27(c, planted):
    t = c.tid()
    ru = {"save": "Сохранить", "cancel": "Отмена", "empty": "Пока ничего нет"}
    if planted:
        del ru[c.rng.choice(["cancel", "empty"])]
    en = {"save": "Save", "cancel": "Cancel", "empty": "Nothing here yet"}
    body = json.dumps({"en": en, "ru": ru}, ensure_ascii=False)
    return dict(target=t, html='<p class="muted">Interface language: English or Russian.</p>',
                css=[], js=f'<script type="application/json" id="{t}">{body}</script>',
                marks=[f'id="{t}"'], aliases=["i18n", "locale", "ru"], variant="ru missing key" if planted else "parity")


# --- nielsen ---------------------------------------------------------------

STUBS = "var projects=[],drafts=[];function render(){}function showUndo(msg,fn){}"


def N01(c, planted):
    t, r = c.tid(), c.rng
    n = r.choice(NAMES)
    if planted:
        body, v = "projects=projects.filter(function(p){return p.id!==id});render();", "no confirm, no undo"
    elif r.random() < 0.5:
        body, v = f"if(!confirm('Delete \"{n}\" and its 12 files? This cannot be undone.'))return;projects=projects.filter(function(p){{return p.id!==id}});render();", "confirm"
    else:
        body, v = "var snap=projects.slice();projects=projects.filter(function(p){return p.id!==id});render();showUndo('Project deleted',function(){projects=snap;render();});", "undo"
    return dict(target=t, html=f'<div class="row"><span>{n} - 12 files</span> <button class="danger" id="{t}" onclick="removeProject(3)">Delete project</button></div>',
                css=[".danger{border:1px solid #a31515;background:#fff;color:#a31515;padding:6px 12px}"],
                js=f"<script>{STUBS}\nfunction removeProject(id){{{body}}}\n</script>",
                marks=["function removeProject", f'id="{t}"'], aliases=["removeProject", ".danger", "Delete project"], variant=v)


def N02(c, planted):
    t, r = c.tid(), c.rng
    sid = f"st-{t[3:]}"
    status = "" if planted else f'<p role="status" class="status" id="{sid}"></p>'
    if planted:
        body, v = "event.preventDefault();fetch('/api/settings',{method:'POST',body:new FormData(event.target)});", "silent"
    elif r.random() < 0.5:
        body = f"event.preventDefault();fetch('/api/settings',{{method:'POST',body:new FormData(event.target)}}).then(function(){{document.getElementById('{sid}').textContent='Settings saved';}});"
        v = "status region"
        status = f'<p role="status" class="status" id="{sid}"></p>'
    else:
        body = "event.preventDefault();var b=event.target.querySelector('button');b.disabled=true;b.textContent='Saving...';fetch('/api/settings',{method:'POST',body:new FormData(event.target)});"
        v, status = "button state", ""
    return dict(target=t, html=(f'<form id="{t}" class="settings" onsubmit="saveSettings(event)">'
                                f'<label>Display name <input name="name" value="{r.choice(NAMES)}"></label> <button type="submit">Save changes</button>{status}</form>'),
                css=[], js=f"<script>function saveSettings(event){{{body}}}</script>",
                marks=["function saveSettings", f'id="{t}"'], aliases=["saveSettings", "form", "Save changes"], variant=v)


def N03(c, planted):
    t, r = c.tid(), c.rng
    if planted:
        text, v = f"Error 0x{r.randint(0x80070000, 0x8007FFFF):X}: ERR_FK_CONSTRAINT_VIOLATION (E{r.randint(1000, 9999)})", "code only"
    else:
        text, v = "Could not save the project: another project already uses that name. Choose a different name and try again.", "plain sentence"
    return dict(target=t, html=f'<div class="err" role="alert" id="{t}">{text}</div>',
                css=[".err{border:1px solid #a31515;background:#fdf1f1;color:#7a1010;padding:8px 12px}"], js="",
                marks=[".err{", f'id="{t}"'], aliases=[".err", "error message", "alert"], variant=v)


def N04(c, planted):
    t, r = c.tid(), c.rng
    cancel, js, v = ' <button type="button">Cancel</button>', "", "cancel button"
    if planted:
        cancel, v = "", "no exit"
    elif r.random() < 0.5:
        cancel, js, v = "", "<script>document.addEventListener('keydown',function(e){if(e.key==='Escape'){closeDialog()}});function closeDialog(){}</script>", "escape key"
    return dict(target=t, html=(f'<div class="modal" role="dialog" aria-modal="true" aria-labelledby="dlg-{t[3:]}" id="{t}"><h2 id="dlg-{t[3:]}">Move 12 files?</h2>'
                                f'<p>Files in {r.choice(NAMES)} will move to the archive.</p><button type="button">Continue</button>{cancel}</div>'),
                css=[".modal{border:1px solid #767676;padding:16px;max-width:360px}"], js=js,
                marks=[".modal{", f'id="{t}"'], aliases=[".modal", "dialog", "modal"], variant=v)


# --- motion ----------------------------------------------------------------

def M01(c, planted):
    t, r = c.tid(), c.rng
    css = ["@keyframes slide-in{from{opacity:0;transform:translateY(24px)}to{opacity:1;transform:none}}",
           ".reveal{animation:slide-in .5s ease-out 1 both;padding:12px 16px;border:1px solid #ccc}"]
    if planted:
        if r.random() < 0.5:
            v = "no reduced-motion rule"
        else:
            css.append("@media (prefers-reduced-motion: reduce){*{animation-duration:.01ms !important;animation-iteration-count:1 !important}}")
            v = "near-zero duration only"
    else:
        css.append("@media (prefers-reduced-motion: reduce){.reveal{animation:none}}")
        v = "reduced route"
    return dict(target=t, html=f'<div class="reveal" id="{t}"><h3>New in this release</h3><p>Exports now include {r.choice(NAMES)} metadata.</p></div>',
                css=css, js="", marks=[".reveal{", "prefers-reduced-motion", "@keyframes slide-in", f'id="{t}"'], aliases=[".reveal", "reveal", "slide-in"], variant=v)


def M02(c, planted):
    t = c.tid()
    label = "" if planted else '<span class="sync-label">Syncing 3 files...</span>'
    return dict(target=t, html=f'<div class="status-row"><span class="dot is-syncing" id="{t}"></span>{label}</div>',
                css=[".dot{display:inline-block;width:10px;height:10px;border-radius:50%;background:#2f6fed;margin-right:8px}",
                     ".dot.is-syncing{animation:pulse 1.2s ease-in-out infinite}", "@keyframes pulse{50%{opacity:.3}}"],
                js="", marks=[".dot{", ".dot.is-syncing{", f'id="{t}"'], aliases=[".dot", "is-syncing", "pulse"], variant="animation only" if planted else "animation plus text")


def M03(c, planted):
    t, r = c.tid(), c.rng
    if planted:
        attr, label, fn, v = "onpointerdown", "Discard draft", "discardDraft", "commit on pointerdown"
    elif r.random() < 0.5:
        attr, label, fn, v = "onclick", "Discard draft", "discardDraft", "commit on click"
    else:
        attr, label, fn, v = "onpointerdown", "Preview row", "highlightRow", "pointerdown on a harmless press"
    body = "drafts.length=0;render();" if fn == "discardDraft" else "document.body.classList.add('peek');"
    return dict(target=t, html=f'<button class="danger" id="{t}" {attr}="{fn}()">{label}</button>',
                css=[".danger{border:1px solid #a31515;background:#fff;color:#a31515;padding:6px 12px}"],
                js=f"<script>{STUBS}\nfunction {fn}(){{{body}}}\n</script>",
                marks=[f"function {fn}", f'id="{t}"'], aliases=[fn, ".danger", label], variant=v)


def M04(c, planted):
    t = c.tid()
    it = "infinite" if planted else "2"
    return dict(target=t, html=f'<div class="glow" id="{t}" aria-hidden="true"></div>',
                css=[f".glow{{width:80px;height:6px;background:#2f6fed;animation:breathe 3s ease-in-out {it}}}", "@keyframes breathe{50%{opacity:.4}}"],
                js="", marks=[".glow{", f'id="{t}"'], aliases=[".glow", "glow", "breathe"], variant="infinite loop" if planted else "two cycles")


def M05(c, planted):
    t = c.tid()
    css = [".has-tip{position:relative;padding:6px 12px;border:1px solid #767676;background:#fff}",
           ".tip{display:none;position:absolute;left:0;top:100%;background:#1a1a1a;color:#fff;padding:6px 8px;width:220px;text-align:left}",
           ".has-tip:hover .tip{display:block}"]
    if not planted:
        css.append(".has-tip:focus-within .tip{display:block}")
    return dict(target=t, html=f'<button type="button" class="has-tip" id="{t}">Retention<span class="tip">Files older than 30 days move to the archive.</span></button>',
                css=css, js="", marks=[".has-tip", ".tip{", f'id="{t}"'], aliases=[".has-tip", ".tip", "Retention"], variant="hover only" if planted else "hover and focus")


# --- scroll ----------------------------------------------------------------

BEATS = [("The route today", "Vans leave the depot at six and take the ring road."),
         ("Where it slows down", "Two junctions near the market account for most of the delay."),
         ("What changes next", "A third lane opens in spring and the schedule moves earlier.")]


def S01(c, planted):
    t, r = c.tid(), c.rng
    if planted:
        steps = "".join(f'<section class="step" data-i="{i}"></section>' for i in range(3))
        data = json.dumps([{"h": h, "p": p} for h, p in BEATS])
        js = (f"<script>var STEPS={data};document.querySelectorAll('.step').forEach(function(el,i){{"
              "el.innerHTML='<h3>'+STEPS[i].h+'</h3><p>'+STEPS[i].p+'</p>';});</script>")
        v = "text injected by script"
    else:
        steps = "".join(f'<section class="step" data-i="{i}"><h3>{h}</h3><p>{p}</p></section>' for i, (h, p) in enumerate(BEATS))
        if r.random() < 0.5:
            js, v = ("<script>var io=new IntersectionObserver(function(es){es.forEach(function(e){e.target.classList.toggle('is-active',e.isIntersecting)})});"
                     "document.querySelectorAll('.step').forEach(function(s){io.observe(s)});</script>"), "static text, class toggle"
        else:
            js, v = "<script>document.getElementById('count').textContent='3 chapters';</script>", "static text, script writes a counter"
    return dict(target=t, html=f'<div class="story" id="{t}">{steps}</div>\n<p id="count" class="muted"></p>',
                css=[".step{min-height:120px;padding:12px 0;border-top:1px solid #ddd}"], js=js,
                marks=['class="story"', ".step{", f'id="{t}"', "STEPS", "innerHTML"], aliases=[".story", ".step", "STEPS"], variant=v)


def S02(c, planted):
    t, r = c.tid(), c.rng
    if planted:
        snap, v = "y mandatory", "mandatory"
    else:
        snap = r.choice(["y proximity", None]); v = snap or "none"
    css = [".snap{height:360px;overflow-y:auto" + (f";scroll-snap-type:{snap}" if snap else "") + "}",
           ".panel{min-height:340px;padding:12px;scroll-snap-align:start;border-bottom:1px solid #ddd}"]
    panels = "".join(f'<section class="panel"><h3>{h}</h3><p>{p}</p></section>' for h, p in BEATS)
    return dict(target=t, html=f'<div class="snap" id="{t}">{panels}</div>', css=css, js="",
                marks=[".snap{", f'id="{t}"'], aliases=[".snap", "scroll-snap-type", "snap"], variant=v)


def S03(c, planted):
    t, r = c.tid(), c.rng
    if planted:
        body, v = "window.addEventListener('wheel',function(e){e.preventDefault();goTo(e.deltaY>0?1:-1);},{passive:false});", "wheel preventDefault"
    elif r.random() < 0.5:
        body, v = "window.addEventListener('wheel',function(e){lastDelta=e.deltaY;},{passive:true});", "passive wheel observer"
    else:
        body, v = "window.addEventListener('keydown',function(e){if(e.key==='ArrowDown'){e.preventDefault();goTo(1);}});", "preventDefault on keydown only"
    return dict(target=t, html='<p class="muted">Use the arrow keys or scroll to move between chapters.</p>', css=[],
                js=f'<script id="{t}">\nvar lastDelta=0;function goTo(n){{}}\n{body}\n</script>',
                marks=[f'id="{t}"', "addEventListener('wheel'", "addEventListener('keydown'"], aliases=["wheel", "preventDefault", "goTo"], variant=v)


def S04(c, planted):
    t, r = c.tid(), c.rng
    if r.random() < 0.5:
        css = ["@keyframes drift{to{transform:translateY(-120px)}}", ".layer{height:80px;animation:drift linear both;animation-timeline:scroll()}"]
        if not planted:
            css.append("@media (prefers-reduced-motion: reduce){.layer{animation:none}}")
        return dict(target=t, html=f'<figure class="layer" id="{t}"><figcaption>Aerial view of {r.choice(PLACES)}</figcaption></figure>', css=css, js="",
                    marks=[".layer{", "@keyframes drift", "prefers-reduced-motion", f'id="{t}"'], aliases=[".layer", "drift", "animation-timeline"],
                    variant="css scroll timeline" + ("" if planted else ", reduced route"))
    inner = "document.getElementById('lyr').style.transform='translateY('+(window.scrollY*-0.4)+'px)';"
    wrapped = f"window.addEventListener('scroll',function(){{{inner}}});"
    if not planted:
        wrapped = f"if(!window.matchMedia('(prefers-reduced-motion: reduce)').matches){{{wrapped}}}"
    return dict(target=t, html=f'<figure class="layer" id="lyr"><figcaption>Aerial view of {r.choice(PLACES)}</figcaption></figure>',
                css=[".layer{height:80px}"], js=f'<script id="{t}">\n{wrapped}\n</script>',
                marks=[f'id="{t}"', "addEventListener('scroll'", "style.transform"], aliases=["lyr", "style.transform", "scroll listener"],
                variant="js scroll transform" + ("" if planted else ", guarded"))


def S05(c, planted):
    t, r = c.tid(), c.rng
    css = [".topbar{position:sticky;top:0;height:64px;background:#fff;border-bottom:1px solid #ccc}"]
    if planted:
        v = "sticky, no scroll padding"
    elif r.random() < 0.5:
        css.append("html{scroll-padding-top:72px}"); v = "scroll padding"
    else:
        css = [".topbar{position:static;height:64px;background:#fff;border-bottom:1px solid #ccc}"]; v = "not sticky"
    html = (f'<header class="topbar" id="{t}"><nav><a href="#ch-a">Overview</a> <a href="#ch-b">Route</a></nav></header>\n'
            f'<h3 id="ch-a">Overview</h3><p>{BEATS[0][1]}</p><h3 id="ch-b">Route</h3><p>{BEATS[1][1]}</p>')
    return dict(target=t, html=html, css=css, js="", marks=[".topbar{", "scroll-padding-top", f'id="{t}"'],
                aliases=[".topbar", "topbar", "scroll-padding-top"], variant=v)


SLOTS = {"L01": L01, "L02": L02, "L03": L03, "L10": L10, "L17": L17, "L19": L19, "L22": L22, "L24": L24, "L27": L27,
         "N01": N01, "N02": N02, "N03": N03, "N04": N04,
         "M01": M01, "M02": M02, "M03": M03, "M04": M04, "M05": M05,
         "S01": S01, "S02": S02, "S03": S03, "S04": S04, "S05": S05}

TITLES = {"layout.html": "Project workspace", "nielsen.html": "Project admin", "motion.html": "Release notes",
          "scroll.html": "Delivery route story"}
BASE = ["*{box-sizing:border-box}",
        "body{font-family:system-ui,sans-serif;font-size:14px;line-height:1.5;color:#1a1a1a;background:#fff;margin:0;padding:24px;max-width:860px}",
        "section.blk{margin:0 0 28px}", ".muted{color:#4a4a4a}", "table.data{border-collapse:collapse}",
        "td,th{padding:4px 12px;text-align:left}"]


def pick_planted(rng, kinds, n):
    """Choose n kinds to plant, at least one per tier when n >= 2."""
    if n <= 0:
        return set()
    n = min(n, len(kinds))
    chosen = []
    if n >= 2:
        for tier in ("obvious", "subtle"):
            pool = [k for k in kinds if oracle.KINDS[k]["tier"] == tier]
            if pool:
                chosen.append(rng.choice(pool))
    rest = [k for k in kinds if k not in chosen]
    rng.shuffle(rest)
    return set(chosen + rest[: n - len(chosen)])


def build_page(c, file, kinds, planted_kinds):
    rng = c.rng
    order = list(kinds)
    rng.shuffle(order)
    slots = [(k, SLOTS[k](c, k in planted_kinds)) for k in order]
    css = BASE + [line for _, s in slots for line in s["css"]]
    body = "\n".join(f'<section class="blk">\n{s["html"]}\n</section>' for _, s in slots)
    js = "\n".join(s["js"] for _, s in slots if s["js"])
    if file == "layout.html":
        body = ('<p>Workspace style guide prohibits left accent rails and uppercase '
                'eyebrow labels.</p>\n' + body)
    html = (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<title>{TITLES[file]}</title>\n<style>\n' + "\n".join(css) + f'\n</style>\n</head>\n<body>\n<main>\n<h1>{TITLES[file]}</h1>\n{body}\n</main>\n{js}\n</body>\n</html>\n')
    return html, slots


def lines_for(html, marks):
    lines = html.splitlines()
    return sorted({i + 1 for i, line in enumerate(lines) for m in marks if m in line})


def generate(seed, out, defects=None, clean=False):
    rng = random.Random(seed)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    items, files = [], {}
    ctx = Ctx(rng)  # one counter for the whole run: element ids are unique across pages
    for file in ("layout.html", "nielsen.html", "motion.html", "scroll.html"):
        kinds = [k for k, m in oracle.KINDS.items() if m["file"] == file]
        n = 0 if clean else (defects if defects is not None else len(kinds) // 2)
        planted_kinds = pick_planted(rng, kinds, n)
        html, slots = build_page(ctx, file, kinds, planted_kinds)
        expected = {s["target"]: (k, k in planted_kinds) for k, s in slots}
        ok, problems = oracle.verify(html, file, expected)
        if not ok:
            raise SystemExit("refusing to emit an unverifiable fixture:\n  " + "\n  ".join(problems))
        (out / file).write_text(html, encoding="utf-8")
        files[file] = {"domain": oracle.KINDS[kinds[0]]["domain"], "sha256": hashlib.sha256(html.encode()).hexdigest()}
        for k, s in slots:
            m = oracle.KINDS[k]
            items.append({"id": s["target"], "kind": k, "file": file, "domain": m["domain"], "ref": m["ref"],
                          "planted": k in planted_kinds, "tier": m["tier"], "owners": m["owners"],
                          "heuristics": m["heuristics"], "selector": f"#{s['target']}", "aliases": s["aliases"],
                          "lines": lines_for(html, s["marks"]), "variant": s["variant"],
                          "why_decidable": m["why_decidable"]})
    manifest = {"seed": seed, "clean": clean, "files": files, "items": items, "rejected": oracle.REJECTED}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--defects", type=int, help="planted defects per page (default: half the kinds)")
    ap.add_argument("--clean", action="store_true", help="plant nothing: every slot is its clean twin")
    a = ap.parse_args(argv)
    m = generate(a.seed, a.out, a.defects, a.clean)
    p = sum(i["planted"] for i in m["items"])
    print(f"wrote {len(m['files'])} pages, {len(m['items'])} slots, {p} planted -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
