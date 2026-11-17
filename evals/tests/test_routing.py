"""Tests for the routing pathway: generator determinism and coverage, scorer maths."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROUTING = Path(__file__).resolve().parents[1] / "routing"


def _load(name):
    spec = importlib.util.spec_from_file_location(f"routing_{name}", ROUTING / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


gen = _load("generate")
sc = _load("score")


def test_deterministic_by_seed():
    a, ma = gen.build(7, gen.DEFAULT_SKILL_DIR)
    b, mb = gen.build(7, gen.DEFAULT_SKILL_DIR)
    assert a == b and ma == mb
    c, _ = gen.build(8, gen.DEFAULT_SKILL_DIR)
    assert a != c  # paraphrase frames and negatives are seed-dependent


def test_every_row_and_flow_yields_cases():
    text = (gen.DEFAULT_SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    rows = gen.parse_table(text)
    cases, manifest = gen.build(1, gen.DEFAULT_SKILL_DIR)
    for i, row in enumerate(rows, 1):
        got = [c for c in cases if c["source"] == f"SKILL.md entry-points row {i}"]
        if row["start"] in gen.EXCLUDED:
            assert not got
            continue
        assert got, f"row {i} produced no cases"
        assert {c["expected"] for c in got} == {row["start"]}
        # every literal phrase appears verbatim
        lits = {c["request"] for c in got if c["variant"] == "literal"}
        assert lits == set(row["phrases"])
    assert {c["flow"] for c in cases if c["kind"] == "flow"} == {f"F{i}" for i in range(1, 7)}
    assert manifest["by_kind"]["negative"] == 10


def test_excluded_skills_never_expected_or_forbidden():
    cases, _ = gen.build(3, gen.DEFAULT_SKILL_DIR)
    for c in cases:
        assert c["expected"] not in gen.EXCLUDED
        assert not set(c["forbidden"]) & set(gen.EXCLUDED)


def test_forbidden_comes_from_not_with_column():
    cases, _ = gen.build(1, gen.DEFAULT_SKILL_DIR)
    row3 = [c for c in cases if c["source"].endswith("row 3")]
    assert row3 and all(c["forbidden"] == ["design-tokens"] for c in row3)


def test_unparseable_table_is_an_error(tmp_path):
    d = tmp_path / "using-humane"
    (d / "references").mkdir(parents=True)
    (d / "SKILL.md").write_text("## Entry points\n\n| a | b |\n| - | - |\n")
    (d / "references" / "flows.md").write_text("")
    with pytest.raises(gen.ParseError):
        gen.build(1, d)


CASES = [
    {"id": "a", "kind": "table", "expected": "jtbd", "forbidden": ["review"]},
    {"id": "b", "kind": "table", "expected": "review", "forbidden": ["layout-rules"]},
    {"id": "c", "kind": "flow", "expected": "walkthrough", "forbidden": []},
    {"id": "d", "kind": "negative", "expected": "none", "forbidden": []},
    {"id": "e", "kind": "negative", "expected": "none", "forbidden": []},
    {"id": "f", "kind": "table", "expected": "setup", "forbidden": []},
]


def test_scorer_metrics():
    run = {
        "a": ["humane:using-humane", "humane:jtbd"],  # correct; router skipped
        "b": ["layout-rules"],                        # wrong and forbidden
        "c": ["nielsen-heuristics"],                  # wrong, not forbidden
        "d": [],                                      # correct negative
        "e": ["review"],                              # false route
        # f missing
    }
    r = sc.score(CASES, run, "with")
    assert r["missing"] == ["f"]
    assert r["top1_accuracy"]["num"] == 1 and r["top1_accuracy"]["den"] == 3
    assert r["forbidden_route_rate"]["num"] == 1 and r["forbidden_route_rate"]["den"] == 2
    assert r["false_route_rate"]["value"] == 0.5
    assert r["negative_accuracy"] == 0.5
    assert r["confusion"]["review"] == {"layout-rules": 1}
    assert r["confusion"]["none"] == {"none": 1, "review": 1}


def test_zero_denominators_are_null():
    r = sc.score(CASES, {}, "without")
    assert r["top1_accuracy"]["value"] is None
    assert r["false_route_rate"]["value"] is None
    assert r["negative_accuracy"] is None


def test_router_only_run_counts_as_no_route():
    r = sc.score(CASES, {"d": ["using-humane"]}, "with")
    assert r["false_route_rate"]["value"] == 0.0


def test_load_run_rejects_bad_line(tmp_path):
    p = tmp_path / "r.jsonl"
    p.write_text('{"id": "a", "skills": []}\nnot json\n')
    with pytest.raises(ValueError):
        sc.load_run(p)
