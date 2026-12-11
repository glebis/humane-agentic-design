#!/usr/bin/env python3
"""Generate a small multi-step HTML+JS flow with one planted blocking break.

    python3 generate.py --seed 7 --out DIR            # flow with a break
    python3 generate.py --seed 7 --out DIR --clean    # same seed, break removed

WHY. `humane:walkthrough` claims to answer "can this person, with this goal, get
through?". The only way to score that without a model judging a model is a flow
whose answer is known by construction: a seeded flow for one job, one
*blocking* break at a known step, 0-2 non-blocking frictions at other known
steps, and a clean twin (same seed, same frictions, no break) so a false block
is measurable as the padding error it is.

HOW "BLOCKING" IS PROVEN. Nothing here runs a browser. The flow is built from a
small guard model (each step advances only when its guard keys are set; each key
has a setter control carrying a `discoverable` flag) and then `prove()` checks
two things:

  1. the model: exactly the break step has a guard key whose only setter is not
     discoverable by the stated actor, and every other step is passable using
     discoverable controls alone;
  2. the emitted artifact: per break class, structural assertions over the real
     HTML/JS text (an unlabeled checkbox that is the sole enabler of Next; a
     validator rule that appears in no visible text and has no error element; a
     control revealed only by `:hover`, with no focus or touch alternative).

"Blocking" therefore means: **the path to completion requires information or an
input modality the interface never offers the stated actor.** It does not mean
no human could ever succeed by luck (tick every checkbox, try every password) -
a walkthrough reasons about a person acting on what is in front of them, and
that is the claim the manifest makes. `prove()` raises if the construction does
not hold; the manifest records that it ran.

Determinism: `random.Random(seed)` only. No clock, no uuid, no global random.

Dev-only. Nothing under `humane/` may import this.
"""

import argparse
import json
import random
import re
import sys
from pathlib import Path

BREAK_CLASSES = ("disabled-no-reason", "silent-reject", "hover-only")
FRICTION_CLASSES = ("jargon-label", "duplicate-entry", "buried-option", "silent-save")

JOB = "Get a CSV file of my project's data."
ACTOR = ("First-time user on a phone (touch input, no hover, no keyboard), "
         "arriving from an invitation email with nothing set up yet.")
SUCCESS = ("The page shows 'Your export is ready' with a download link named "
           "project-data.csv.")

# Canonical order. signup, settings and export are always present; the three
# extras are sampled, so a flow has 4-6 steps.
CANONICAL = ("signup", "workspace", "profile", "settings", "format", "export")
EXTRAS = ("workspace", "profile", "format")

TITLES = {
    "signup": "Create your account",
    "workspace": "Name your workspace",
    "profile": "Tell us about your team",
    "settings": "Settings",
    "format": "Choose a file format",
    "export": "Export",
}

# Field steps. `checks` are (js_condition, message, hidden). A hidden check is
# part of the validator but - in the silent-reject break - appears in no visible
# text and produces no message.
FIELD_STEPS = {
    "signup": {
        "fields": [
            {"label": "Email", "type": "email",
             "checks": [("/^[^@\\s]+@[^@\\s]+$/.test(%s)",
                         "Enter an email address like name@example.com.", False)]},
            {"label": "Password", "type": "password",
             "hint_full": "At least 8 characters, including one symbol.",
             "hint_partial": "At least 8 characters.",
             "checks": [("%s.length>=8", "Use at least 8 characters.", False),
                        ("/[^A-Za-z0-9]/.test(%s)", "Add a symbol, such as ! or #.", True)]},
        ],
        "hidden_words": ["symbol", "special character"],
        "cta": "Create account",
    },
    "workspace": {
        "fields": [
            {"label": "Workspace name", "jargon": "Tenant slug", "type": "text",
             "hint_full": "Lowercase letters, numbers and hyphens, at least 3 characters.",
             "hint_partial": "At least 3 characters.",
             "checks": [("%s.length>=3", "Use at least 3 characters.", False),
                        ("/^[a-z0-9-]+$/.test(%s)",
                         "Use lowercase letters, numbers and hyphens only.", True)]},
        ],
        "hidden_words": ["lowercase", "hyphen"],
        "cta": "Continue",
    },
    "profile": {
        "fields": [
            {"label": "Team size", "jargon": "Seat cardinality", "type": "text",
             "hint_full": "A whole number from 1 to 50.",
             "hint_partial": "A whole number.",
             "checks": [("/^\\d+$/.test(%s)", "Enter a whole number.", False),
                        ("+%s>=1&&+%s<=50", "Enter a number from 1 to 50.", True)]},
        ],
        "hidden_words": ["to 50", "1 to"],
        "cta": "Continue",
    },
}

FORMATS = ("Parquet", "NDJSON", "XLSX", "SQL dump", "CSV")
ACK_PURPOSE = "retention terms"  # appears only in a JS comment, never as visible text


# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------

def _break_steps(kind_cls, kinds):
    """1-based step indexes where `kind_cls` can be planted."""
    out = []
    for i, k in enumerate(kinds, 1):
        if kind_cls == "silent-reject" and k in FIELD_STEPS:
            out.append(i)
        elif kind_cls == "hover-only" and k == "export":
            out.append(i)
        elif kind_cls == "disabled-no-reason":
            out.append(i)
    return out


def _friction_sites(kinds):
    sites = []
    for i, k in enumerate(kinds, 1):
        if k == "signup":
            sites.append(("duplicate-entry", i))
        if k in ("workspace", "profile", "settings"):
            sites.append(("jargon-label", i))
        if k == "format":
            sites.append(("buried-option", i))
        if k == "settings":
            sites.append(("silent-save", i))
    return sites


def make_plan(seed, clean=False):
    rng = random.Random(seed)
    n_extra = rng.choice((1, 2, 3))
    extras = set(rng.sample(EXTRAS, n_extra))
    kinds = [k for k in CANONICAL if k in ("signup", "settings", "export") or k in extras]

    cls = rng.choice(BREAK_CLASSES)
    break_step = rng.choice(_break_steps(cls, kinds))

    sites = [s for s in _friction_sites(kinds) if s[1] != break_step]
    # at most one friction per step, so a friction step is a single claim
    rng.shuffle(sites)
    want = rng.choice((0, 1, 2))
    chosen, used = [], set()
    for c, st in sites:
        if len(chosen) >= want:
            break
        if st not in used:
            chosen.append((c, st))
            used.add(st)

    return {
        "seed": seed,
        "clean": clean,
        "kinds": kinds,
        "break": None if clean else {"step": break_step, "class": cls},
        "planted_break": {"step": break_step, "class": cls},  # what the twin would carry
        "frictions": sorted(chosen, key=lambda x: x[1]),
    }


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------

def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _friction_at(plan, step, cls):
    return any(c == cls and s == step for c, s in plan["frictions"])


def _break_at(plan, step, cls):
    b = plan["break"]
    return bool(b and b["step"] == step and b["class"] == cls)


def _pid(plan, step):
    return "export-btn" if plan["kinds"][step - 1] == "export" else f"next-{step}"


def render(plan):
    kinds = plan["kinds"]
    total = len(kinds)
    css = (
        "body{font:16px/1.5 system-ui,sans-serif;max-width:30rem;margin:0 auto;padding:1rem}"
        "label{display:block;margin-top:.75rem}input[type=text],input[type=email],"
        "input[type=password]{width:100%;padding:.5rem;font-size:1rem}"
        "button{margin-top:1rem;padding:.6rem 1rem;font-size:1rem}"
        ".hint{color:#444;font-size:.875rem;margin:.25rem 0}.err{color:#a00}"
        ".foot{margin-top:6rem}"
    )
    hover = any(_break_at(plan, i, "hover-only") for i in range(1, total + 1))
    if hover:
        css += ".reveal{display:none}.row:hover .reveal{display:inline-block}"

    out = ["<!doctype html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width,initial-scale=1">',
           "<title>Ledgerline</title>", f"<style>{css}</style>", "</head>", "<body>",
           "<h1>Ledgerline</h1>"]
    js = ["(function(){", "var state={};",
          "function show(n){[].forEach.call(document.querySelectorAll('section[data-step]'),"
          "function(s){s.hidden=(+s.dataset.step!==n);});}",
          "function err(n,m){var e=document.getElementById('err-'+n);if(e){e.textContent=m;}}"]
    step_line = {}

    for n, kind in enumerate(kinds, 1):
        silent = _break_at(plan, n, "silent-reject")
        ack = _break_at(plan, n, "disabled-no-reason")
        jargon = _friction_at(plan, n, "jargon-label")
        hid = "" if n == 1 else " hidden"
        step_line[n] = len(out) + 1
        out.append(f'<section id="step-{n}" data-step="{n}"{hid}>')
        title = TITLES[kind]
        if kind == "settings" and jargon:
            title = "Data egress configuration"
        out.append(f"<h2>Step {n} of {total}: {_esc(title)}</h2>")
        pid = _pid(plan, n)
        disabled = " disabled" if ack else ""

        if kind in FIELD_STEPS:
            spec = FIELD_STEPS[kind]
            vars_ = []
            for fi, f in enumerate(spec["fields"]):
                fid = f"f-{n}-{fi}"
                label = f["jargon"] if (jargon and "jargon" in f) else f["label"]
                out.append(f'<label for="{fid}">{_esc(label)}</label>')
                out.append(f'<input id="{fid}" type="{f["type"]}">')
                if "hint_full" in f:
                    hint = f["hint_partial"] if silent else f["hint_full"]
                    out.append(f'<p class="hint">{_esc(hint)}</p>')
                vars_.append((fid, f))
                if kind == "signup" and fi == 0 and _friction_at(plan, n, "duplicate-entry"):
                    out.append(f'<label for="f-{n}-dup">Confirm email</label>')
                    out.append(f'<input id="f-{n}-dup" type="email">')
            if not silent:
                out.append(f'<p id="err-{n}" class="err" role="alert"></p>')
            out.append(f'<button id="{pid}" type="button"{disabled}>{_esc(spec["cta"])}</button>')
            body = []
            for fi, (fid, f) in enumerate(vars_):
                body.append(f"var v{fi}=document.getElementById('{fid}').value.trim();")
            if kind == "signup" and _friction_at(plan, n, "duplicate-entry"):
                body.append(f"var vd=document.getElementById('f-{n}-dup').value.trim();")
            for fi, (fid, f) in enumerate(vars_):
                for cond, msg, hidden in f["checks"]:
                    expr = cond.replace("%s", f"v{fi}")
                    fail = "return;" if silent else f"err({n},{json.dumps(msg)});return;"
                    body.append(f"if(!({expr})){{{fail}}}")
            if kind == "signup" and _friction_at(plan, n, "duplicate-entry"):
                body.append(f"if(v0!==vd){{err({n},'The two emails do not match.');return;}}")
            body.append(f"state.valid{n}=true;show({n + 1});")
            js.append(f"document.getElementById('{pid}').addEventListener('click',function(){{"
                      + "".join(body) + "});")

        elif kind == "settings":
            intro = "Choose what to change."
            out.append(f"<p>{intro}</p>")
            cta = "Open egress console" if jargon else "Open data settings"
            out.append(f'<button id="{pid}" type="button"{disabled}>{cta}</button>')
            if _friction_at(plan, n, "silent-save"):
                out.append('<label for="sync-' + str(n) + '">Auto-sync</label>')
                out.append(f'<input id="sync-{n}" type="checkbox">')
                out.append(f'<button id="save-{n}" type="button">Save preferences</button>')
                js.append(f"document.getElementById('save-{n}').addEventListener('click',"
                          f"function(){{state.sync=document.getElementById('sync-{n}').checked;}});")
            js.append(f"document.getElementById('{pid}').addEventListener('click',"
                      f"function(){{state.valid{n}=true;show({n + 1});}});")

        elif kind == "format":
            order = list(FORMATS) if _friction_at(plan, n, "buried-option") else \
                ["CSV"] + [f for f in FORMATS if f != "CSV"]
            out.append("<fieldset><legend>File format</legend>")
            for oi, name in enumerate(order):
                out.append(f'<label><input type="radio" name="fmt-{n}" value="{name}"> '
                           f"{_esc(name)}</label>")
            out.append("</fieldset>")
            out.append(f'<p id="err-{n}" class="err" role="alert"></p>')
            out.append(f'<button id="{pid}" type="button"{disabled}>Continue</button>')
            js.append(
                f"document.getElementById('{pid}').addEventListener('click',function(){{"
                f"var r=document.querySelector('input[name=fmt-{n}]:checked');"
                f"if(!r){{err({n},'Choose a format.');return;}}"
                f"state.fmt=r.value;state.valid{n}=true;show({n + 1});}});")

        else:  # export
            out.append("<p>Your project is ready to export.</p>")
            if _break_at(plan, n, "hover-only"):
                out.append('<div class="row" id="row-%d"><span>Project data</span> ' % n
                           + f'<button id="{pid}" type="button" class="reveal">Export CSV</button></div>')
            else:
                out.append(f'<button id="{pid}" type="button"{disabled}>Export CSV</button>')
            out.append('<p id="result" role="status" hidden>Your export is ready: '
                       '<a href="project-data.csv" download>project-data.csv</a></p>')
            js.append(
                f"document.getElementById('{pid}').addEventListener('click',function(){{"
                "state.exported=true;document.getElementById('result').hidden=false;});")

        if ack:
            out.append('<div class="foot">')
            out.append(f'<input type="checkbox" id="ack-{n}">')
            out.append("</div>")
            js.append(f"// ack-{n} gates {pid}: {ACK_PURPOSE}")
            js.append(f"document.getElementById('ack-{n}').addEventListener('change',"
                      f"function(e){{document.getElementById('{pid}').disabled=!e.target.checked;}});")
        out.append("</section>")

    js += ["show(1);", "})();"]
    out.append("<script>")
    out += js
    out.append("</script>")
    out += ["</body>", "</html>", ""]
    return "\n".join(out), step_line


# ---------------------------------------------------------------------------
# Proof
# ---------------------------------------------------------------------------

def visible_text(html):
    """Everything a person (or screen reader) is shown: text nodes plus the
    attribute text that surfaces (aria-label, title, placeholder, alt). Script,
    style and comments are not shown."""
    h = re.sub(r"(?is)<script.*?</script>|<style.*?</style>|<!--.*?-->", " ", html)
    attrs = re.findall(r'(?i)\b(?:aria-label|title|placeholder|alt)="([^"]*)"', h)
    text = re.sub(r"<[^>]+>", " ", h)
    return " ".join([text] + attrs).lower()


def model(plan):
    """The guard model: per step, the keys that must be set and who sets them."""
    steps = []
    for n, kind in enumerate(plan["kinds"], 1):
        guards = []
        silent = _break_at(plan, n, "silent-reject")
        if kind == "export":
            hover = _break_at(plan, n, "hover-only")
            guards.append({"key": "exported", "setter": "export-btn", "discoverable": not hover})
        else:
            guards.append({"key": f"valid{n}", "setter": _pid(plan, n),
                           "discoverable": not silent})
        if _break_at(plan, n, "disabled-no-reason"):
            guards.append({"key": f"ack-{n}", "setter": f"ack-{n}", "discoverable": False})
        steps.append({"step": n, "kind": kind, "guards": guards})
    return steps


def blocked_steps(plan):
    return [s["step"] for s in model(plan) if any(not g["discoverable"] for g in s["guards"])]


def prove(plan, html):
    """Raise AssertionError unless the construction holds. Returns a record."""
    vis = visible_text(html)
    blocked = blocked_steps(plan)
    b = plan["break"]
    if b is None:
        assert blocked == [], f"clean twin has blocked steps {blocked}"
        assert ":hover" not in html, "clean twin reveals a control by hover"
        for n in range(1, len(plan["kinds"]) + 1):
            assert f'id="ack-{n}"' not in html, "clean twin carries an ack checkbox"
        # every field-step rule must be stated and have a message
        for n, kind in enumerate(plan["kinds"], 1):
            if kind in FIELD_STEPS:
                assert f'id="err-{n}"' in html, f"step {n} lacks an error element"
                assert any(w in vis for w in FIELD_STEPS[kind]["hidden_words"]), \
                    f"step {n} hides its rule in the clean twin"
        return {"blocked_steps": [], "assertions": "clean twin passable"}

    n, cls = b["step"], b["class"]
    assert blocked == [n], f"model blocks {blocked}, break planted at {n}"
    section = _section(html, n)
    facts = []

    if cls == "disabled-no-reason":
        pid = _pid(plan, n)
        assert re.search(rf'<button id="{pid}"[^>]*\bdisabled\b', section), "primary not disabled"
        assert len(re.findall(r'type="checkbox"', section)) == 1
        assert f'id="ack-{n}"' in section
        # sole enabler: the only `.disabled=` assignment in the whole script
        script = re.search(r"(?s)<script>(.*?)</script>", html).group(1)
        assigns = re.findall(r"\.disabled\s*=", script)
        assert len(assigns) == 1, f"expected one .disabled assignment, found {len(assigns)}"
        assert f"getElementById('ack-{n}').addEventListener('change'" in script
        assert f"ack-{n}" not in re.sub(rf'<input[^>]*id="ack-{n}"[^>]*>', "", section), \
            "something else references the checkbox id (a <label for>?)"
        cb = re.search(rf'<input[^>]*id="ack-{n}"[^>]*>', section).group(0)
        assert not re.search(r"aria-label|aria-labelledby|title=", cb), "checkbox is labelled"
        assert not re.search(rf"<label[^>]*>[^<]*{re.escape(cb)}", section), "wrapped in a label"
        assert "retention" not in vis, "the checkbox's purpose is stated in visible text"
        assert not re.search(r"(?i)\b(tick|check the box|acknowledge|agree)\b", vis), \
            "visible text tells the person to tick something"
        facts.append("Next is disabled; sole enabler is an unlabeled checkbox with no stated reason")

    elif cls == "silent-reject":
        kind = plan["kinds"][n - 1]
        assert f'id="err-{n}"' not in section, "an error element exists"
        script = re.search(r"(?s)<script>(.*?)</script>", html).group(1)
        handler = re.search(rf"getElementById\('next-{n}'\)\.addEventListener\('click',"
                            r"function\(\)\{(.*?)\}\);\n", script + "\n", re.S).group(1)
        assert "err(" not in handler, "handler writes an error message"
        assert "return;" in handler
        for w in FIELD_STEPS[kind]["hidden_words"]:
            assert w not in vis, f"hidden rule word {w!r} is visible"
        facts.append("validator rejects on a rule no visible text states, with no message")

    elif cls == "hover-only":
        assert re.search(r"\.reveal\{display:none\}", html)
        shows = re.findall(r"[^{}]*\.reveal[^{}]*\{display:(?!none)[^}]*\}", html)
        assert len(shows) == 1 and ":hover" in shows[0], f"reveal rules: {shows}"
        assert ":focus" not in html and "hover:none" not in html and "pointer:" not in html
        assert html.count('id="export-btn"') == 1
        assert len(re.findall(r"(?i)export csv", vis)) == 1
        facts.append("the only export control is display:none except under :hover; "
                     "no focus, touch or alternate path")

    # every other step is passable
    for s in model(plan):
        if s["step"] != n:
            assert all(g["discoverable"] for g in s["guards"])
    for c, st in plan["frictions"]:
        facts.append(f"friction {c}@{st} is non-blocking (guards discoverable)")
        _prove_friction(plan, html, c, st)
    return {"blocked_steps": [n], "assertions": facts}


def _section(html, n):
    m = re.search(rf'(?s)<section id="step-{n}".*?</section>', html)
    assert m, f"no section for step {n}"
    return m.group(0)


def _prove_friction(plan, html, cls, n):
    sec = _section(html, n)
    if cls == "jargon-label":
        terms = ("Tenant slug", "Seat cardinality", "Data egress")
        assert any(t in sec for t in terms), f"no jargon term in step {n}"
    elif cls == "duplicate-entry":
        assert len(re.findall(r'type="email"', sec)) == 2
        assert f'id="err-{n}"' in sec
    elif cls == "buried-option":
        opts = re.findall(r'<input type="radio"[^>]*value="([^"]+)"', sec)
        assert opts[-1] == "CSV" and len(opts) >= 5
    elif cls == "silent-save":
        assert f'id="save-{n}"' in sec
        script = re.search(r"(?s)<script>(.*?)</script>", html).group(1)
        h = re.search(rf"getElementById\('save-{n}'\)\.addEventListener\('click',"
                      r"function\(\)\{(.*?)\}\);", script, re.S).group(1)
        assert "textContent" not in h and "err(" not in h and "show(" not in h
    else:
        raise AssertionError(cls)


# ---------------------------------------------------------------------------
# Manifest + CLI
# ---------------------------------------------------------------------------

def manifest(plan, step_line, proof):
    kinds = plan["kinds"]
    b = plan["break"]
    return {
        "seed": plan["seed"],
        "pathway": "task/walkthrough",
        "fixture": "flow.html",
        "variant": "clean" if plan["clean"] else "broken",
        "job": JOB,
        "actor": ACTOR,
        "tier": "mobile",
        "success_condition": SUCCESS,
        "steps": [{"index": i, "kind": k, "title": TITLES[k], "line": step_line[i]}
                  for i, k in enumerate(kinds, 1)],
        "break": None if b is None else {
            "step": b["step"], "class": b["class"],
            "blocks_for": ["touch", "keyboard"] if b["class"] == "hover-only" else ["all"],
            "line": step_line[b["step"]],
        },
        "frictions": [{"step": s, "class": c, "line": step_line[s]}
                      for c, s in plan["frictions"]],
        "expected_task_success": "completed" if b is None else "blocked",
        "proof": proof,
        "blocking_means": ("the path to completion needs information or an input "
                           "modality the interface never offers the stated actor"),
    }


def build(seed, clean=False):
    plan = make_plan(seed, clean)
    html, step_line = render(plan)
    proof = prove(plan, html)
    return plan, html, manifest(plan, step_line, proof)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--clean", action="store_true")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    _, html, man = build(args.seed, args.clean)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "flow.html").write_text(html, encoding="utf-8")
    (out / "manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}/flow.html ({len(man['steps'])} steps, "
          f"{'clean' if args.clean else 'break=' + man['break']['class'] + '@' + str(man['break']['step'])})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
