from dtokens import export_design_md, rationale, resolve, validate

KEY = rationale.RATIONALE_KEY


def _tree(value, block):
    return {"space": {"$type": "dimension", "gutter": {
        "$value": value, "$extensions": {KEY: block}}}}


def _warn(tree):
    return rationale.warnings(tree, resolve.resolve(tree))


def test_absent_rationale_is_silent():
    tree = {"space": {"$type": "dimension", "gutter": {"$value": "32px"}}}
    assert _warn(tree) == []


def test_complete_rationale_inside_range_is_silent():
    tree = _tree("32px", {"why": "one gutter that reads at 360px",
                          "range": ["24px", "40px"]})
    assert _warn(tree) == []


def test_missing_why_warns():
    warns = _warn(_tree("32px", {"range": ["24px", "40px"]}))
    assert any("no 'why'" in w for w in warns)


def test_value_outside_range_warns():
    warns = _warn(_tree("48px", {"why": "x", "range": ["24px", "40px"]}))
    assert any("outside its declared range" in w for w in warns)


def test_reversed_bounds_still_measure():
    assert _warn(_tree("32px", {"why": "x", "range": ["40px", "24px"]})) == []


def test_unit_mismatch_is_unmeasured_not_a_violation():
    warns = _warn(_tree("2rem", {"why": "x", "range": ["24px", "40px"]}))
    assert any("unmeasured, not a violation" in w for w in warns)
    assert not any("outside" in w for w in warns)


def test_unmeasurable_value_is_unmeasured():
    warns = _warn(_tree("clamp(1rem, 2vw, 2rem)", {"why": "x", "range": ["1rem", "2rem"]}))
    assert any("unmeasured" in w for w in warns)


def test_malformed_range_warns():
    warns = _warn(_tree("32px", {"why": "x", "range": ["wide"]}))
    assert any("must be [min, max]" in w for w in warns)


def test_dtcg_object_values_measure():
    tree = _tree({"value": 32, "unit": "px"}, {"why": "x", "range": ["24px", "40px"]})
    assert _warn(tree) == []


def test_alias_carries_its_own_rationale_not_the_targets():
    tree = {"space": {"$type": "dimension",
                      "base": {"$value": "8px", "$extensions": {KEY: {"why": "grid unit"}}},
                      "gap": {"$value": "{space.base}"}}}
    resolved = resolve.resolve(tree)
    assert "rationale" in resolved["space.base"]
    assert "rationale" not in resolved["space.gap"]


def test_validate_warnings_include_rationale():
    warns = validate.warnings(_tree("48px", {"why": "x", "range": ["24px", "40px"]}))
    assert any("outside its declared range" in w for w in warns)


def test_design_md_renders_decisions_table():
    tree = _tree("32px", {"why": "one gutter that reads at 360px",
                          "range": ["24px", "40px"], "except": ["dense tables"],
                          "approved": {"by": "design lead", "date": "2026-12-03"}})
    md = export_design_md.to_design_md(resolve.resolve(tree), "t")
    assert "## Decisions" in md
    assert "one gutter that reads at 360px" in md
    assert "24px – 40px" in md and "dense tables" in md
    assert "design lead · 2026-12-03" in md


def test_design_md_without_rationale_has_no_decisions():
    tree = {"space": {"$type": "dimension", "gutter": {"$value": "32px"}}}
    assert "## Decisions" not in export_design_md.to_design_md(resolve.resolve(tree), "t")
