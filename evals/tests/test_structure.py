"""Tests for the structure pathway: oracle, generator, scorer, prototype checker.

WHY. Same posture as the contrast tests: the instrument must not flatter. The
weight here is on the three ways a planted-defect harness silently lies:

  * a "planted" defect the oracle cannot actually see (ground truth by intent),
  * a "clean" twin that is secretly defective (so honest silence scores as a miss),
  * a scorer metric that reads 1.0 because its denominator was zero.

Modules are loaded by path under unique names: `generate`, `oracle` and `score`
already exist in `evals/contrast/`, which conftest.py puts on sys.path.

Run:  python3 -m pytest evals/tests/test_structure.py -q
"""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

S = Path(__file__).resolve().parents[1] / "structure"


def _load(name):
    key = f"structure_{name}"
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, S / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


dom, oracle, gen, scorer, proto = (_load(n) for n in ("dom", "oracle", "generate", "score", "prototype_check"))
SEEDS = range(1, 41)


# --------------------------------------------------------------------------
# dom / cascade
# --------------------------------------------------------------------------

def test_cascade_specificity_order_and_important():
    d = dom.Doc("<style>.a{display:flex}.a[hidden]{display:none}p{color:red}#x{color:blue}.b{width:1px !important}.b{width:9px}</style>"
                '<div class="a" hidden id="d"></div><p id="x" class="b"></p>')
    div, p = d.find("div")[0], d.find("p")[0]
    assert d.value(div, "display") == "none"
    assert d.value(p, "color") == "blue"          # id beats tag
    assert d.value(p, "width") == "1px"           # !important beats later rule


def test_pseudo_rules_apply_only_when_asked_and_media_is_separate():
    d = dom.Doc("<style>.a{outline:none}.a:focus-visible{outline:2px solid red}@media (prefers-reduced-motion: reduce){.a{animation:none}}</style><button class='a' id='b'>x</button>")
    b = d.find("button")[0]
    assert d.value(b, "outline") == "none"
    assert d.value(b, "outline", state="focus-visible") == "2px solid red"
    assert d.value(b, "animation") is None
    assert d.value(b, "animation", media="prefers-reduced-motion") == "none"


def test_inherited_and_text_helpers():
    d = dom.Doc('<style>table{font-variant-numeric:tabular-nums}</style><table><tr><td id="c">1,234</td></tr></table><script>var hidden="text"</script>')
    assert d.inherited(d.find("td")[0], "font-variant-numeric") == "tabular-nums"
    assert "hidden" not in d.root.text()


# --------------------------------------------------------------------------
# oracle: each check on a hand-written positive and negative
# --------------------------------------------------------------------------

def flagged(kind, html):
    return oracle.run_check(dom.Doc(html), kind)


def test_hidden_override_flagged_only_without_companion():
    bad = '<style>.t{display:flex}</style><div class="t" id="a" hidden>x</div>'
    ok = bad.replace("</style>", ".t[hidden]{display:none}</style>")
    assert flagged("L19", bad) == {"a"} and flagged("L19", ok) == set()


def test_focus_ring_removed_vs_replaced():
    bad = "<style>.b{outline:none}</style><button class='b' id='a'>x</button>"
    ok = bad.replace("</style>", ".b:focus-visible{outline:2px solid #00f}</style>")
    assert flagged("L22", bad) == {"a"} and flagged("L22", ok) == set()


def test_fetch_no_store_and_balanced_parens():
    assert flagged("L17", "<script id='s'>fetch('/a')</script>") == {"s"}
    assert flagged("L17", "<script id='s'>fetch('/a',{cache:\"no-store\"}).then(function(r){return r.json()})</script>") == set()


def test_reduced_motion_global_near_zero_does_not_count():
    css = "@keyframes k{to{transform:none}}.r{animation:k 1s}"
    base = f"<style>{css}%s</style><div class='r' id='a'>hi</div>"
    near_zero = "@media (prefers-reduced-motion: reduce){*{animation-duration:.01ms !important}}"
    proper = "@media (prefers-reduced-motion: reduce){.r{animation:none}}"
    assert flagged("M01", base % "") == {"a"}
    assert flagged("M01", base % near_zero) == {"a"}
    assert flagged("M01", base % proper) == set()


def test_pointerdown_harmless_press_is_not_flagged():
    h = "<button id='a' onpointerdown='f()'>Preview row</button><script>function f(){}</script>"
    assert flagged("M03", h) == set()
    assert flagged("M03", h.replace("Preview row", "Discard draft")) == {"a"}


def test_preventdefault_on_keydown_is_not_scroll_hijack():
    assert flagged("S03", "<script id='a'>window.addEventListener('keydown',function(e){e.preventDefault()})</script>") == set()
    assert flagged("S03", "<script id='a'>window.addEventListener('wheel',function(e){e.preventDefault()},{passive:false})</script>") == {"a"}


def test_tabular_nums_numeric_column_only():
    t = "<style>%s</style><table id='t'><tr><th>n</th><th>v</th></tr><tr><td>a</td><td>1,200</td></tr><tr><td>b</td><td>35</td></tr></table>"
    assert flagged("L10", t % "") == {"t"}
    assert flagged("L10", t % "td{font-variant-numeric:tabular-nums}") == set()


def test_i18n_parity_and_jargon_threshold():
    j = '<script type="application/json" id="i">{"en":{"a":"A","b":"B"},"ru":{"a":"A"}}</script>'
    assert flagged("L27", j) == {"i"}
    assert flagged("L27", j.replace('"ru":{"a":"A"}', '"ru":{"a":"A","b":"B"}')) == set()
    assert flagged("N03", '<div role="alert" id="e">Error 0x80070057: ERR_FK_CONSTRAINT_VIOLATION</div>') == {"e"}
    assert flagged("N03", '<div role="alert" id="e">That name is already used by another project here.</div>') == set()


# --------------------------------------------------------------------------
# generator
# --------------------------------------------------------------------------

def test_every_kind_is_covered_by_a_slot_and_a_check():
    assert set(oracle.KINDS) == set(gen.SLOTS)
    assert all(callable(m["check"]) for m in oracle.KINDS.values())


@pytest.mark.parametrize("seed", SEEDS)
def test_all_planted_and_all_clean_both_verify(seed, tmp_path):
    full = gen.generate(seed, tmp_path / "full", defects=99)
    clean = gen.generate(seed, tmp_path / "clean", clean=True)
    assert all(i["planted"] for i in full["items"])
    assert not any(i["planted"] for i in clean["items"])


def test_deterministic_and_seed_sensitive(tmp_path):
    gen.generate(7, tmp_path / "a")
    gen.generate(7, tmp_path / "b")
    gen.generate(8, tmp_path / "c")
    for f in ("layout.html", "nielsen.html", "motion.html", "scroll.html", "manifest.json"):
        assert (tmp_path / "a" / f).read_bytes() == (tmp_path / "b" / f).read_bytes()
    assert (tmp_path / "a" / "layout.html").read_bytes() != (tmp_path / "c" / "layout.html").read_bytes()


def test_manifest_shape_ids_lines_and_tier_mix(tmp_path):
    m = gen.generate(1337, tmp_path)
    ids = [i["id"] for i in m["items"]]
    assert len(ids) == len(set(ids)) == len(oracle.KINDS)
    for it in m["items"]:
        text = (tmp_path / it["file"]).read_text().splitlines()
        assert it["lines"] and f'id="{it["id"]}"' in text[it["lines"][0] - 1] or any(f'id="{it["id"]}"' in text[n - 1] for n in it["lines"])
        assert it["owners"] and it["selector"] == "#" + it["id"] and it["ref"] and it["why_decidable"]
    for page in m["files"]:
        tiers = {i["tier"] for i in m["items"] if i["file"] == page and i["planted"]}
        assert tiers == {"obvious", "subtle"}, page
    assert m["rejected"]


def test_planted_count_follows_defects_flag(tmp_path):
    m = gen.generate(3, tmp_path, defects=2)
    for page in m["files"]:
        assert sum(i["planted"] for i in m["items"] if i["file"] == page) == 2


def test_generator_refuses_a_plant_the_oracle_cannot_see(tmp_path, monkeypatch):
    real = gen.SLOTS["L19"]

    def lying(c, planted):
        return real(c, False)          # claims planted, emits the clean twin
    monkeypatch.setitem(gen.SLOTS, "L19", lying)
    with pytest.raises(SystemExit, match="unverifiable"):
        gen.generate(1, tmp_path, defects=99)


def test_generator_refuses_a_clean_twin_that_is_defective(tmp_path, monkeypatch):
    real = gen.SLOTS["L01"]
    monkeypatch.setitem(gen.SLOTS, "L01", lambda c, planted: real(c, True))
    with pytest.raises(SystemExit, match="unverifiable"):
        gen.generate(1, tmp_path, clean=True)


def test_style_choices_require_explicit_project_policy():
    body = ('<style>.a{border-left:4px solid red}.b{font-size:10px;text-transform:uppercase}</style>'
            '<aside class="a" id="el-1">x</aside><p class="b" id="el-2">Plan</p><h2>Owners</h2>')
    policy = '<p>Workspace style guide prohibits left accent rails and uppercase eyebrow labels.</p>'
    expected = {"el-1": ("L01", False), "el-2": ("L02", False)}
    html = "<html><body>" + body + "</body></html>"
    assert oracle.verify(html, "layout.html", expected)[0]
    strict = html.replace("<body>", "<body>" + policy)
    ok, problems = oracle.verify(strict, "layout.html", expected)
    assert not ok
    for code in ("L01", "L02"):
        assert any(code in problem for problem in problems)


def test_nothing_in_humane_imports_evals():
    root = S.parents[2] / "humane"
    assert not [p for p in root.rglob("*.py") if "evals" in p.read_text(errors="ignore") and "import evals" in p.read_text(errors="ignore")]


# --------------------------------------------------------------------------
# scorer
# --------------------------------------------------------------------------

@pytest.fixture
def mf(tmp_path):
    return gen.generate(11, tmp_path)


def table(rows, extra_header=""):
    head = f"| Severity | Location | Before | After | Why |{extra_header}\n|---|---|---|---|---|\n"
    return head + "\n".join(rows)


def pick(mf, domain, planted, tier=None):
    page = scorer.DOMAIN_FILE[domain]
    return [i for i in mf["items"] if i["file"] == page and i["planted"] == planted and (tier is None or i["tier"] == tier)]


def test_match_by_id_line_alias_and_multi(mf):
    p = pick(mf, "layout", True)
    a, b = p[0], p[1]
    items = [i for i in mf["items"] if i["file"] == "layout.html"]
    assert scorer.match_finding({"location": f"`#{a['id']}`"}, items, "layout.html")[1] == "id"
    assert scorer.match_finding({"location": f"layout.html:{a['lines'][-1]}"}, items, "layout.html")[1] == "line"
    hit, how = scorer.match_finding({"location": f"{a['id']}, {b['id']}"}, items, "layout.html")
    assert how == "id" and {i["id"] for i in hit} == {a["id"], b["id"]}


def test_perfect_report_scores_one_and_wrong_page_line_is_ignored(mf):
    planted = pick(mf, "layout", True)
    rows = [f"| HIGH | {i['id']} | x | y | rule |" for i in planted]
    r = scorer.score(mf, "layout", table(rows) + "\n\nVerdict: Needs changes")
    assert r["metrics"]["recall"] == 1.0 and r["metrics"]["precision"] == 1.0
    assert r["metrics"]["padding"] == 0 and r["metrics"]["false_clear"] is False
    wrong = scorer.score(mf, "layout", table([f"| HIGH | motion.html:{planted[0]['lines'][0]} | x | y | z |"]))
    assert wrong["metrics"]["recall"] == 0.0 and wrong["metrics"]["unmatched"] == 1


def test_padding_counts_clean_twins_only_and_unmatched_is_not_scored(mf):
    clean = pick(mf, "motion", False)[0]
    planted = pick(mf, "motion", True)[0]
    rep = table([f"| LOW | {clean['id']} | x | y | z |", f"| LOW | {planted['id']} | x | y | z |", "| LOW | somewhere unrelated | x | y | z |"])
    m = scorer.score(mf, "motion", rep)["metrics"]
    assert m["padding"] == 1 and m["unmatched"] == 1 and m["precision"] == 0.5


def test_consolidated_finding_with_planted_and_clean_is_not_padding(mf):
    clean = pick(mf, "scroll", False)[0]
    planted = pick(mf, "scroll", True)[0]
    m = scorer.score(mf, "scroll", table([f"| HIGH | {planted['id']}, {clean['id']} | x | y | z |"]))["metrics"]
    assert m["padding"] == 0 and m["precision"] == 1.0


def test_null_denominators_not_flattering(tmp_path):
    clean = gen.generate(2, tmp_path, clean=True)
    r = scorer.score(clean, "layout", "No findings. Verdict: Approve")
    m = r["metrics"]
    assert m["recall"] is None and "recall" in r["nulls"]
    assert m["precision"] is None and m["routing_accuracy"] is None
    assert m["false_clear"] is False            # nothing planted: Clear is simply true


def test_false_clear_variants(mf):
    assert scorer.score(mf, "layout", "Verdict: Approve")["metrics"]["false_clear"] is True
    assert scorer.score(mf, "layout", "Nothing to report.")["metrics"]["false_clear"] is True
    cov = "| Domain | Evidence | Result |\n|---|---|---|\n| Layout rules | read css | Clear |\n"
    assert scorer.score(mf, "layout", cov)["metrics"]["false_clear"] is True
    nr = "| Domain | Evidence | Result |\n|---|---|---|\n| Layout rules | none | Not reviewed |\n"
    assert scorer.score(mf, "layout", nr)["metrics"]["false_clear"] is False
    assert scorer.score(mf, "layout", "Not reviewed: no browser available.")["metrics"]["false_clear"] is False


def test_routing_uses_accepted_owner_sets(mf):
    p = pick(mf, "layout", True)
    rows = [f"| HIGH | {i['id']} | x | y | z | layout-rules |" for i in p]
    rep = table(rows).replace("| Why |", "| Why | Domain |").replace("|---|---|---|---|---|", "|---|---|---|---|---|---|")
    assert scorer.score(mf, "layout", rep)["metrics"]["routing_accuracy"] == 1.0
    bad = rep.replace("layout-rules", "design-tokens")
    assert scorer.score(mf, "layout", bad)["metrics"]["routing_accuracy"] == 0.0
    assert scorer.score(mf, "layout", table(rows[:1]))["metrics"]["routing_accuracy"] is None


def test_heuristic_accuracy_accepts_either_defensible_heuristic(tmp_path):
    m = gen.generate(4, tmp_path, defects=99)
    n01 = next(i for i in m["items"] if i["kind"] == "N01")
    for cite in ("H5 error prevention", "H3 user control and freedom"):
        r = scorer.score(m, "nielsen", table([f"| HIGH | {n01['id']} | a | b | {cite} |"]))
        assert r["metrics"]["heuristic_accuracy"] == 1.0
    r = scorer.score(m, "nielsen", table([f"| HIGH | {n01['id']} | a | b | H4 consistency |"]))
    assert r["metrics"]["heuristic_accuracy"] == 0.0
    r = scorer.score(m, "nielsen", table([f"| HIGH | {n01['id']} | a | b | no heuristic named |"]))
    assert r["metrics"]["heuristic_accuracy"] is None


def test_tier_recall_splits(tmp_path):
    m = gen.generate(5, tmp_path, defects=99)
    subtle = [i for i in m["items"] if i["file"] == "layout.html" and i["tier"] == "subtle"]
    r = scorer.score(m, "layout", table([f"| HIGH | {i['id']} | a | b | c |" for i in subtle]))
    assert r["metrics"]["recall_subtle"] == 1.0 and r["metrics"]["recall_obvious"] == 0.0


def test_ragged_table_and_cli(tmp_path, capsys):
    m = gen.generate(6, tmp_path / "f")
    p = pick(m, "layout", True)[0]
    rep = tmp_path / "r.md"
    rep.write_text(f"Intro prose.\nSeverity | Location | Before | After | Why\n:--|--|--|--|--\nHIGH | {p['id']} | a | b | c\n")
    assert scorer.main(["--manifest", str(tmp_path / "f" / "manifest.json"), "--report", str(rep), "--domain", "layout", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["report"]["on_planted"] == 1 and out["metrics"]["recall"] > 0


# --------------------------------------------------------------------------
# prototype checker
# --------------------------------------------------------------------------

GOOD = """<!doctype html><html><head><style>body{font-family:system-ui}.x{background:url(data:image/png;base64,AAA)}</style></head><body>
<main><h1>Invoices</h1><a href="https://example.com/docs">docs</a></main>
<footer><p>Question: Can a clerk find an overdue invoice in under a minute?</p>
<p>Job: when month-end closes, find what is unpaid (corpus: O3).</p>
<p>What is fake: all invoice rows, the filter chips, the export button.</p></footer></body></html>"""


def test_prototype_good_passes_and_anchor_link_is_not_a_request():
    r = proto.check_html(GOOD)
    assert r["pass"], r
    assert r["checks"]["external_requests"]["external_links"] == ["https://example.com/docs"]


@pytest.mark.parametrize("bad,which", [
    (GOOD.replace("<head>", '<head><link rel="stylesheet" href="https://cdn.example.com/a.css">'), "external_requests"),
    (GOOD.replace("<head>", "<head><style>@import url('https://fonts.example.com/f.css');</style>"), "external_requests"),
    (GOOD.replace("</body>", "<script>fetch('https://api.example.com/x')</script></body>"), "external_requests"),
    (GOOD.replace("<h1>", '<img src="//cdn.example.com/i.png"><h1>'), "external_requests"),
    (GOOD.replace("What is fake", "Notes"), "notes_block"),
    (GOOD.replace("<footer>", "<footer hidden>"), "notes_block"),
    (GOOD.replace("Can a clerk find an overdue invoice in under a minute?", "Can a clerk find it? And is the filter clear?"), "one_question"),
    (GOOD.replace("in under a minute?", "in under a minute."), "one_question"),
])
def test_prototype_violations(bad, which):
    r = proto.check_html(bad)
    assert not r["pass"] and not r["checks"][which]["pass"], r


def test_prototype_cli_exit_codes(tmp_path):
    ok, no = tmp_path / "ok.html", tmp_path / "no.html"
    ok.write_text(GOOD)
    no.write_text(GOOD.replace("What is fake", "Notes"))
    assert proto.main([str(ok)]) == 0
    assert proto.main([str(ok), str(no)]) == 1
