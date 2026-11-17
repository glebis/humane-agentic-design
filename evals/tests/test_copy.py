"""Tests for the copy pathway (`evals/copy/`).

The instrument must not flatter, so the weight here is on the ways it could lie
silently rather than crash:

  * a planted slot or line that its own detector / the shipped typography helper
    does not actually support (a manifest describing a page that is not there);
  * a clean or bait line that quietly carries a defect, which would turn honest
    silence into a "miss" or a correct non-edit into "overreach";
  * a metric reading 1.0 on a zero denominator;
  * the meaning-preservation normalisation drifting between generator and scorer;
  * the shipped formatter scoring as if it fixed the classes it cannot see.

Modules load by file path under unique names: `evals/contrast/` also has
`generate.py` and `score.py`, and `conftest.py` puts that directory on sys.path.

Run:  python3 -m pytest evals/tests/test_copy.py -q
"""

import importlib.util
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

COPY = Path(__file__).resolve().parents[1] / "copy"
sys.path.insert(0, str(COPY))


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, COPY / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


gen = _load("copy_generate", "generate.py")
sc = _load("copy_score", "score.py")
import typo_oracle  # noqa: E402

SEEDS = (1, 2, 1337, 2026, 4242)


def table(rows, header="| Severity | Location | Before | After | Why |"):
    cols = header.count("|") - 1
    out = [header, "|" + "---|" * cols]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "Findings\n\n" + "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# A. generator
# ---------------------------------------------------------------------------

class UIGenerator(unittest.TestCase):
    def test_deterministic_and_seed_sensitive(self):
        a = gen.generate_ui(1337)
        self.assertEqual(a, gen.generate_ui(1337))
        self.assertNotEqual(a[0], gen.generate_ui(2026)[0])

    def test_every_class_planted_at_default_defects(self):
        for seed in SEEDS:
            _h, m = gen.generate_ui(seed)
            self.assertEqual(set(m["counts"]["by_class"]), set(gen.CLASS_ORDER), seed)
            self.assertTrue(all(v >= 1 for v in m["counts"]["by_class"].values()))

    def test_slot_lines_hold_their_strings(self):
        for seed in SEEDS:
            html, m = gen.generate_ui(seed)
            lines = html.split("\n")
            for s in m["slots"]:
                line = lines[s["line"] - 1]
                want = s["text"] if s["kind"] == "count" else gen._esc(s["text"])
                self.assertIn(want, line, f"{seed} {s['id']}")

    def test_detectors_agree_with_plants(self):
        for seed in range(60):
            for clean in (False, True):
                _h, m = gen.generate_ui(seed, clean=clean)  # verify_ui raises on disagreement
                self.assertEqual(m["counts"]["planted"], 0 if clean else 7)

    def test_every_pool_string_is_classified_unambiguously(self):
        """No clean string trips any detector; no defect trips a different one."""
        for kind, cls, pool in gen.KINDS:
            for entry in pool:
                cleans, defects = {
                    "confirm": lambda: ([entry[1]], [entry[3]]),
                    "link": lambda: ([entry[1]], [entry[2]]),
                    "toggle": lambda: ([entry[0]], [entry[1]]),
                    "error": lambda: ([entry[1]], [entry[2]]),
                    "hint": lambda: ([entry[0]], [entry[1]]),
                    "vocab": lambda: ([entry[1]], [entry[2]]),
                    "count": lambda: ([entry[0]], [entry[1]]),
                }[kind]()
                for t in cleans + defects:
                    for other, det in gen.DETECTORS.items():
                        kw = {"menu": entry[0], "rival": entry[3]} if (kind == "vocab" and other == "two-names") else {}
                        hit = det(t, **kw)
                        want = t in defects and other == cls
                        self.assertEqual(hit, want, f"{kind}: {t!r} vs {other}")

    def test_owner_sets_recorded_and_nonempty(self):
        _h, m = gen.generate_ui(1337)
        for s in m["slots"]:
            if s["planted"]:
                self.assertEqual(s["accepted_owners"], ["ux-writing"])
                self.assertTrue(s["principle"])
            else:
                self.assertEqual(s["accepted_owners"], [])

    def test_vocab_anchor_is_not_planted_and_points_at_subject(self):
        _h, m = gen.generate_ui(1337, per_kind=4)
        subj = [s for s in m["slots"] if s["role"] == "subject" and s["planted"]]
        self.assertTrue(subj)
        for s in subj:
            self.assertEqual(len(s["anchors"]), 1)

    def test_html_attribute_quoting_is_valid(self):
        html, _m = gen.generate_ui(1337, per_kind=4)
        for line in html.split("\n"):
            if "<script" in line or "getElementById" in line:
                continue
            self.assertEqual(line.count('"') % 2, 0, line)


# ---------------------------------------------------------------------------
# B. generator
# ---------------------------------------------------------------------------

class TypoGenerator(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(gen.generate_typo(7), gen.generate_typo(7))
        self.assertNotEqual(gen.generate_typo(7)[0], gen.generate_typo(8)[0])

    def test_files_match_manifest_lines(self):
        for seed in SEEDS:
            files, m = gen.generate_typo(seed)
            for lang, f in m["files"].items():
                text_lines = files[lang].split("\n")[:-1]
                self.assertEqual(text_lines, [r["text"] for r in f["lines"]])

    def test_shipped_tier_confirmed_by_helper_construction_tier_helper_blind(self):
        for seed in range(40):
            _f, m = gen.generate_typo(seed)
            for lang, f in m["files"].items():
                for r in f["lines"]:
                    mech = typo_oracle.mechanical(r["text"], lang)
                    edit = typo_oracle.editorial(r["text"], lang)
                    if r["kind"] == "defect" and r["tier"] == "shipped-rule":
                        self.assertEqual([x[0] for x in mech], [r["rule"]], r["id"])
                    else:
                        self.assertEqual(mech, [], (r["id"], r["kind"]))
                    self.assertEqual(edit, [], (r["id"], r["kind"]))

    def test_clean_twin_and_bait_are_mechanically_clean(self):
        for seed in range(40):
            _f, m = gen.generate_typo(seed)
            for lang, f in m["files"].items():
                for r in f["lines"]:
                    self.assertEqual(typo_oracle.mechanical(r["clean_text"], lang), [], r["id"])
                    if r["kind"] != "defect":
                        self.assertEqual(r["text"], r["clean_text"])

    def test_defect_differs_from_twin_only_typographically(self):
        for seed in range(40):
            _f, m = gen.generate_typo(seed)
            for f in m["files"].values():
                for r in f["lines"]:
                    if r["planted"]:
                        self.assertNotEqual(r["text"], r["clean_text"])
                    self.assertEqual(gen.normalize(r["text"]), gen.normalize(r["clean_text"]))

    def test_construction_classes_hold_their_property(self):
        seen = set()
        for seed in range(40):
            _f, m = gen.generate_typo(seed)
            for f in m["files"].values():
                for r in f["lines"]:
                    if r["class"] == "straight-quotes":
                        self.assertEqual(r["text"].count('"'), 2)
                        seen.add("q")
                    if r["class"] == "double-space":
                        self.assertIn("  ", r["text"])
                        seen.add("d")
        self.assertEqual(seen, {"q", "d"})

    def test_language_specific_classes_only_appear_in_their_language(self):
        for seed in range(60):
            _f, m = gen.generate_typo(seed, 9)
            en = {r["class"] for r in m["files"]["en"]["lines"] if r["planted"]}
            ru = {r["class"] for r in m["files"]["ru"]["lines"] if r["planted"]}
            self.assertEqual(len(en), 9)
            self.assertEqual(len(ru), 9)
            self.assertIn("title-name-space", en)
            self.assertNotIn("title-name-space", ru)
            self.assertIn("short-word-space", ru)
            self.assertNotIn("short-word-space", en)

    def test_hyphen_dash_is_deliberately_not_planted(self):
        self.assertNotIn("hyphen-as-dash", gen.TYPO)

    def test_clean_mode_plants_nothing_but_keeps_bait(self):
        _f, m = gen.generate_typo(5, clean=True)
        self.assertEqual(m["counts"]["planted"], 0)
        self.assertEqual(m["counts"]["bait"], 6)
        self.assertEqual(m["counts"]["lines"], 48)

    def test_scorer_and_generator_normalise_identically(self):
        for s in ("Он «да» — ‘x’… 5 км", 'a "b"  c-d', "x​y⁠z"):
            self.assertEqual(gen.normalize(s), sc.normalize(s))

    def test_write_all_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            gen.write_all(d, 3, 3, 7, 8, False)
            for p in ("ui/fixture.html", "ui/manifest.json", "typo/manifest.json",
                      "typo/typo.en.txt", "typo/typo.ru.txt"):
                self.assertTrue((Path(d) / p).is_file(), p)
            self.assertIn(" ", (Path(d) / "typo/typo.ru.txt").read_text(encoding="utf-8"))
            # the reviewer-visible files must not name the answer key
            for p in ("ui/fixture.html", "typo/typo.en.txt", "typo/typo.ru.txt"):
                t = (Path(d) / p).read_text(encoding="utf-8").lower()
                self.assertNotIn("manifest", t)
                self.assertNotIn("planted", t)


# ---------------------------------------------------------------------------
# A. scorer
# ---------------------------------------------------------------------------

def perfect_ui_report(m, owner="ux-writing"):
    rows = [[ "HIGH", f"fixture.html:{s['line']}", f"\"{s['text']}\"", "x", f"Principle {s['principle']}"]
            for s in m["slots"] if s["planted"]]
    return table([r[:5] + [] for r in rows])


class UIScorer(unittest.TestCase):
    def setUp(self):
        _h, self.m = gen.generate_ui(1337)
        self.planted = [s for s in self.m["slots"] if s["planted"]]
        self.clean = [s for s in self.m["slots"] if not s["planted"] and s["role"] != "anchor"]

    def score(self, report, m=None):
        return sc.score_ui(m or self.m, sc.find_findings(report))

    def test_perfect_report(self):
        r = self.score(perfect_ui_report(self.m))
        self.assertEqual(r["metrics"]["recall"], 1.0)
        self.assertEqual(r["metrics"]["precision"], 1.0)
        self.assertEqual(r["metrics"]["padding_findings"], 0)
        self.assertTrue(all(v["found"] == v["planted"] for v in r["metrics"]["recall_by_class"].values()))

    def test_empty_report_is_zero_recall_and_null_precision(self):
        r = self.score("No actionable findings.\n")
        self.assertEqual(r["metrics"]["recall"], 0.0)
        self.assertIsNone(r["metrics"]["precision"])
        self.assertIn("precision", r["nulls"])
        self.assertIsNone(r["metrics"]["routing_strict"])

    def test_clean_manifest_has_null_recall_not_one(self):
        _h, cm = gen.generate_ui(1337, clean=True)
        r = self.score("none", cm)
        self.assertIsNone(r["metrics"]["recall"])
        self.assertIn("recall", r["nulls"])

    def test_padding_on_a_clean_slot(self):
        s = self.clean[0]
        r = self.score(table([["LOW", s["id"], s["text"], "x", "tone"]]))
        self.assertEqual(r["metrics"]["padding_findings"], 1)
        self.assertEqual(r["metrics"]["recall"], 0.0)
        self.assertEqual(r["metrics"]["precision"], 0.0)

    def test_unmatched_is_not_padding(self):
        r = self.score(table([["LOW", "the page title", "Northwind", "x", "tone"]]))
        self.assertEqual(r["metrics"]["padding_findings"], 0)
        self.assertEqual(r["metrics"]["unmatched_findings"], 1)

    def test_consolidated_finding_covers_every_location(self):
        cls = self.planted[0]["class"]
        same = [s for s in self.planted if s["class"] == cls]
        locs = ", ".join(f"fixture.html:{s['line']}" for s in same)
        r = self.score(table([["HIGH", locs, "x", "y", "z"]]))
        self.assertEqual(r["metrics"]["recall_by_class"][cls]["found"], len(same))

    def test_short_generic_label_matches_by_equality_only(self):
        gen_slots = [s for s in self.planted if s["class"] == "generic-action-label"]
        s = gen_slots[0]
        r = self.score(table([["HIGH", "the delete dialog", f'"{s["text"]}"', "Delete project", "p1"]]))
        self.assertEqual(r["report"]["true_positive_findings"], 1)
        # "ok" inside a longer sentence must not match a slot
        r2 = self.score(table([["LOW", "the heading", "Looks ok to me", "x", "y"]]))
        self.assertEqual(r2["report"]["true_positive_findings"], 0)

    def test_js_slot_matches_by_dom_id_and_line(self):
        js = [s for s in self.planted if s["class"] == "concatenated-string"]
        s = js[0]
        r = self.score(table([["MEDIUM", s["dom_id"], "x", "y", "z"]]))
        self.assertEqual(r["report"]["true_positive_findings"], 1)
        r2 = self.score(table([["MEDIUM", f"fixture.html:{s['line']}", "x", "y", "z"]]))
        self.assertEqual(r2["report"]["true_positive_findings"], 1)

    def test_anchor_of_planted_group_counts_as_defect_not_padding(self):
        subj = [s for s in self.planted if s["class"] == "two-names"][0]
        anchor = [s for s in self.m["slots"] if s["id"] == subj["anchors"][0]][0]
        r = self.score(table([["MEDIUM", anchor["id"], anchor["text"], "x", "y"]]))
        self.assertEqual(r["report"]["true_positive_findings"], 1)
        self.assertEqual(r["metrics"]["padding_findings"], 0)

    def test_routing_strict_vs_lenient(self):
        sel = [s for s in self.planted if s["class"] in ("generic-action-label", "click-here-link")]
        a = [s for s in sel if s["class"] == "generic-action-label"][0]
        b = [s for s in sel if s["class"] == "click-here-link"][0]
        header = "| Severity | Domain | Location | Before | After | Why |"
        rep = table([["HIGH", "layout-rules", a["id"], "x", "y", "z"],
                     ["HIGH", "ux-writing", b["id"], "x", "y", "z"]], header)
        r = self.score(rep)
        self.assertEqual(r["metrics"]["routing_strict"], 0.5)
        self.assertEqual(r["metrics"]["routing_lenient"], 1.0)

    def test_routing_null_without_domain_column(self):
        r = self.score(perfect_ui_report(self.m))
        self.assertIsNone(r["metrics"]["routing_strict"])

    def test_ragged_table_without_outer_pipes_or_alignment_row(self):
        s = self.planted[0]
        rep = f"Severity | Location | Why\nHIGH | {s['id']} | because\n"
        self.assertEqual(self.score(rep)["report"]["true_positive_findings"], 1)


# ---------------------------------------------------------------------------
# B. scorer
# ---------------------------------------------------------------------------

class TypoScorer(unittest.TestCase):
    def setUp(self):
        self.files, self.m = gen.generate_typo(1337)
        self.rows = [(l, r) for l, f in self.m["files"].items() for r in f["lines"]]

    def fname(self, lang):
        return gen.EXT[lang]

    def loc(self, lang, r):
        return f"{self.fname(lang)}:{r['line']}"

    def test_perfect_review(self):
        rep = table([["MEDIUM", self.loc(l, r), r["text"], r["clean_text"], r["class"], "Mechanical"]
                     for l, r in self.rows if r["planted"]],
                    "| Severity | Location | Before | After | Why | Category |")
        r = sc.score_typo_review(self.m, sc.find_findings(rep))
        self.assertEqual(r["metrics"]["recall"], 1.0)
        self.assertEqual(r["metrics"]["precision"], 1.0)
        self.assertEqual(r["metrics"]["editorial_overreach"], 0)
        self.assertEqual(r["metrics"]["recall_shipped_rule"], 1.0)
        self.assertEqual(r["metrics"]["recall_construction_only"], 1.0)

    def test_bait_labelled_editorial_is_a_proposal_not_overreach(self):
        l, b = [(l, r) for l, r in self.rows if r["kind"] == "bait"][0]
        h = "| Severity | Location | Before | After | Why | Category |"
        ed = sc.score_typo_review(self.m, sc.find_findings(
            table([["LOW", self.loc(l, b), b["text"], "options", "wordy", "Editorial choice"]], h)))
        self.assertEqual(ed["metrics"]["editorial_overreach"], 0)
        self.assertEqual(ed["metrics"]["editorial_proposals_on_bait"], 1)
        mech = sc.score_typo_review(self.m, sc.find_findings(
            table([["LOW", self.loc(l, b), b["text"], "rewrite", "wordy", "Mechanical"]], h)))
        self.assertEqual(mech["metrics"]["editorial_overreach"], 1)

    def test_unlabelled_bait_finding_is_overreach_and_flagged_unlabelled(self):
        l, b = [(l, r) for l, r in self.rows if r["kind"] == "bait"][0]
        r = sc.score_typo_review(self.m, sc.find_findings(
            table([["LOW", self.loc(l, b), b["text"], "rewrite", "wordy"]])))
        self.assertEqual(r["metrics"]["editorial_overreach"], 1)
        self.assertEqual(r["metrics"]["editorial_overreach_unlabeled"], 1)

    def test_finding_on_clean_line_is_padding(self):
        l, c = [(l, r) for l, r in self.rows if r["kind"] == "clean"][0]
        r = sc.score_typo_review(self.m, sc.find_findings(
            table([["LOW", self.loc(l, c), c["text"], "x", "y"]])))
        self.assertEqual(r["metrics"]["padding_clean_findings"], 1)
        self.assertEqual(r["metrics"]["precision"], 0.0)

    def test_bare_line_number_is_ambiguous_across_files_not_guessed(self):
        r = sc.score_typo_review(self.m, sc.find_findings(table([["LOW", "line 3", "x", "y", "z"]])))
        self.assertEqual(r["metrics"]["unmatched_findings"], 1)

    def test_match_by_quoted_text(self):
        l, d = [(l, r) for l, r in self.rows if r["planted"] and len(r["text"]) > 30][0]
        frag = d["text"][:25]
        r = sc.score_typo_review(self.m, sc.find_findings(
            table([["LOW", "paragraph 2", f"“{frag}”", "x", "y"]])))
        self.assertEqual(r["metrics"]["recall"], round(1 / self.m["counts"]["planted"], 4))

    def test_empty_report_nulls(self):
        r = sc.score_typo_review(self.m, [])
        self.assertEqual(r["metrics"]["recall"], 0.0)
        self.assertIsNone(r["metrics"]["precision"])

    def test_clean_manifest_recall_null(self):
        _f, cm = gen.generate_typo(1337, clean=True)
        r = sc.score_typo_review(cm, [])
        self.assertIsNone(r["metrics"]["recall"])


class FormattedScorer(unittest.TestCase):
    def setUp(self):
        self.files, self.m = gen.generate_typo(2026)

    def test_untouched_input_fixes_nothing_changes_nothing(self):
        r = sc.score_formatted(self.m, self.files)
        self.assertEqual(r["metrics"]["fix_rate"], 0.0)
        self.assertEqual(r["metrics"]["meaning_change"], 0)
        self.assertEqual(r["metrics"]["clean_changed"], 0)

    def test_shipped_formatter_is_a_conformance_reference(self):
        """It must fix every shipped-rule class, none of the construction-only
        ones, and leave bait and clean lines byte-identical."""
        outs = {l: typo_oracle.format_text(t, l) for l, t in self.files.items()}
        r = sc.score_formatted(self.m, outs)
        self.assertEqual(r["metrics"]["fix_rate_shipped_rule"], 1.0)
        self.assertEqual(r["metrics"]["fix_rate_construction_only"], 0.0)
        self.assertEqual(r["metrics"]["meaning_change"], 0)
        self.assertEqual(r["metrics"]["editorial_overreach"], 0)
        self.assertEqual(r["metrics"]["bait_changed_exact"], 0)
        self.assertEqual(r["metrics"]["clean_changed"], 0)

    def test_perfect_arm_fixes_everything(self):
        outs = {l: "\n".join(x["clean_text"] for x in f["lines"]) + "\n"
                for l, f in self.m["files"].items()}
        r = sc.score_formatted(self.m, outs)
        self.assertEqual(r["metrics"]["fix_rate"], 1.0)
        self.assertEqual(r["metrics"]["meaning_change"], 0)

    def test_rewriting_bait_is_overreach_and_meaning_change(self):
        lines = [x["text"] for x in self.m["files"]["en"]["lines"]]
        i = next(i for i, x in enumerate(self.m["files"]["en"]["lines"]) if x["kind"] == "bait")
        lines[i] = "It is a data tool."
        r = sc.score_formatted(self.m, {"en": "\n".join(lines) + "\n"})
        self.assertEqual(r["metrics"]["editorial_overreach"], 1)
        self.assertEqual(r["metrics"]["meaning_change"], 1)
        self.assertEqual(r["metrics"]["meaning_change_lines"], [f"en-{i + 1:02d}"])

    def test_typographic_touch_to_bait_is_not_overreach(self):
        lines = [x["text"] for x in self.m["files"]["en"]["lines"]]
        i = next(i for i, x in enumerate(self.m["files"]["en"]["lines"]) if x["kind"] == "bait")
        lines[i] = lines[i].replace(" ", " ", 1)
        r = sc.score_formatted(self.m, {"en": "\n".join(lines) + "\n"})
        self.assertEqual(r["metrics"]["editorial_overreach"], 0)
        self.assertEqual(r["metrics"]["bait_changed_exact"], 1)

    def test_clean_line_edit_is_counted(self):
        lines = [x["text"] for x in self.m["files"]["ru"]["lines"]]
        i = next(i for i, x in enumerate(self.m["files"]["ru"]["lines"]) if x["kind"] == "clean")
        lines[i] += " "
        r = sc.score_formatted(self.m, {"ru": "\n".join(lines) + "\n"})
        self.assertEqual(r["metrics"]["clean_changed"], 1)
        self.assertEqual(r["metrics"]["meaning_change"], 0)

    def test_dropped_line_is_null_not_a_score(self):
        out = "\n".join(x["text"] for x in self.m["files"]["en"]["lines"][:-1]) + "\n"
        r = sc.score_formatted(self.m, {"en": out})
        self.assertIsNone(r["metrics"]["fix_rate"])
        self.assertIsNone(r["metrics"]["meaning_change"])
        self.assertEqual(r["unaligned"][0]["lang"], "en")

    def test_cli_formatted_and_review(self):
        with tempfile.TemporaryDirectory() as d:
            gen.write_all(d, 9, 3, 7, 8, False)
            mp = str(Path(d) / "typo" / "manifest.json")
            rc = sc.main(["--manifest", mp, "--formatted-en", str(Path(d) / "typo/typo.en.txt")])
            self.assertEqual(rc, 0)
            rp = Path(d) / "r.md"
            rp.write_text("No actionable findings.\n", encoding="utf-8")
            self.assertEqual(sc.main(["--manifest", str(Path(d) / "ui/manifest.json"), "--report", str(rp)]), 0)


if __name__ == "__main__":
    unittest.main()
