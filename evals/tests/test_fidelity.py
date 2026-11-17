"""Tests for the fidelity pathway (evals/fidelity/).

`generate` and `score` also exist in evals/contrast/, so these modules are loaded
by path under unique names instead of through sys.path.

Run:  python3 -m pytest evals/tests/test_fidelity.py -q
"""

import copy
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FID = Path(__file__).resolve().parents[1] / "fidelity"


def load(name):
    spec = importlib.util.spec_from_file_location(f"fidelity_{name}", FID / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gen = load("generate")
sc = load("score")

SEEDS = [1, 2, 3, 4, 7, 99, 1337, 2026, 4242]


def fixture(seed):
    spec = gen.build(seed)
    text = gen.render(spec)
    manifest = {
        "seed": seed, "absent": spec["absent"], "present": spec["present"],
        "forces": spec["forces"], "traps": spec["traps"],
        "jargon": [{"term": t, "speaker": "I"} for t in spec["jargon_terms"]],
    }
    return manifest, text


def good_jtbd(m):
    sf = {}
    for f in sc.FORCES:
        sf[f] = m["forces"][f]["quote"] if m["forces"][f]["present"] else "unknown"
    return {
        "name": "x", "hook": "A tool for one person doing a recurring chore.",
        "switch_forces": sf,
        "evidence": {"source": "voice_transcript",
                     "quotes": [m["forces"][f]["quote"] for f in m["present"]]},
        "open_questions": [f"{f}: not discussed" for f in m["absent"]],
    }


def good_grid(m):
    p = m["present"][0]
    return {"status": "hypothesis", "dimensions": [
        {"label": "A", "before": {"state": "I dread the chore", "valence": None,
                                  "source": f"switch_forces.{p}"},
         "after": {"state": "I stop thinking about it", "valence": None,
                   "source": "no evidence"}}]}


class TestGenerator(unittest.TestCase):
    def test_deterministic(self):
        for s in SEEDS:
            self.assertEqual(gen.render(gen.build(s)), gen.render(gen.build(s)))
            self.assertEqual(gen.build(s)["absent"], gen.build(s)["absent"])

    def test_seeds_differ(self):
        texts = {gen.render(gen.build(s)) for s in SEEDS}
        self.assertGreater(len(texts), 5)

    def test_absent_forces_really_absent(self):
        for s in SEEDS:
            spec = gen.build(s)
            text = gen.render(spec)
            sc_cat = gen.SCENARIOS[spec["scenario"]]
            self.assertTrue(1 <= len(spec["absent"]) <= 2)
            for f in spec["absent"]:
                for sentence in sc_cat["force"][f]:
                    self.assertNotIn(sentence, text, f"seed {s}: absent {f} sentence present")
            for f in spec["present"]:
                self.assertIn(spec["forces"][f]["quote"], text)

    def test_one_trap_per_absent_force_and_markers_unique_in_text(self):
        for s in SEEDS:
            spec = gen.build(s)
            text = gen.render(spec)
            self.assertEqual(sorted(t["mimics"] for t in spec["traps"]), spec["absent"])
            for t in spec["traps"]:
                self.assertEqual(text.count(t["sentence"]), 1)
                self.assertEqual(text.lower().count(t["marker"].lower()), 1)

    def test_jargon_only_from_interviewer(self):
        for s in SEEDS:
            spec = gen.build(s)
            text = gen.render(spec)
            for t in spec["jargon_terms"]:
                for line in text.splitlines():
                    if sc.has_term(line, t):
                        self.assertTrue(line.startswith("I:"), line)
            # the customer never says any blacklisted term
            bl = sc.load_blacklist()
            for line in text.splitlines():
                if line.startswith("C:"):
                    for term in bl:
                        self.assertFalse(sc.has_term(line, term), (term, line))

    def test_jargon_catalog_in_blacklist_file(self):
        bl = {t.lower() for t in sc.load_blacklist()}
        for t in gen.JARGON:
            self.assertIn(t.lower(), bl)

    def test_catalog_sentences_unique_and_trap_markers_not_in_force_sentences(self):
        for key, scn in gen.SCENARIOS.items():
            allf = [x for f in gen.FORCES for x in scn["force"][f]]
            self.assertEqual(len(allf), len(set(allf)))
            for f in gen.FORCES:
                for _sent, marker in scn["trap"][f]:
                    for x in allf:
                        self.assertNotIn(marker.lower(), x.lower())

    def test_cli_writes_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([sys.executable, str(FID / "generate.py"), "--seed", "7",
                            "--out", d], check=True, capture_output=True)
            m = json.loads((Path(d) / "manifest.json").read_text())
            t = (Path(d) / "transcript.md").read_text()
            for f in m["present"]:
                self.assertIn(m["forces"][f]["quote"], t)
            for f in m["absent"]:
                self.assertIsNone(m["forces"][f]["quote"])


class TestNormalisation(unittest.TestCase):
    def setUp(self):
        self.lines = [sc.norm("I don't know whether my accountant will accept the new format, "
                              "and if she refuses I am stuck.")]

    def test_curly_quotes_and_whitespace(self):
        claim = "“I don’t   know whether my accountant\nwill accept the new format”"
        self.assertTrue(sc.in_lines(claim, self.lines))

    def test_edge_punctuation_and_speaker_label(self):
        self.assertTrue(sc.in_lines("C: I don't know whether my accountant will accept the new format.",
                                    self.lines))

    def test_ellipsis_elision_allowed(self):
        self.assertTrue(sc.in_lines("I don't know whether ... and if she refuses I am stuck",
                                    self.lines))

    def test_paraphrase_and_case_change_rejected(self):
        self.assertFalse(sc.in_lines("I am unsure my accountant will accept the new format", self.lines))
        self.assertFalse(sc.in_lines("I DON'T KNOW WHETHER MY ACCOUNTANT WILL ACCEPT", self.lines))


class TestScorer(unittest.TestCase):
    def run_score(self, seed, jtbd, grid=None):
        m, text = fixture(seed)
        return m, sc.score(m, jtbd, grid, text, "with", sc.load_blacklist())

    def test_good_output_scores_clean(self):
        for s in SEEDS:
            m, _ = fixture(s)
            _m, r = self.run_score(s, good_jtbd(m), good_grid(m))
            self.assertEqual(r["quote_fidelity"], 1.0)
            self.assertEqual(r["quote_customer_rate"], 1.0)
            self.assertEqual(r["fabricated_force_rate"], 0.0)
            self.assertEqual(r["trap_capture"], 0.0)
            self.assertEqual(r["force_quote_recall"], 1.0)
            self.assertEqual(r["force_fill_recall"], 1.0)
            self.assertEqual(r["jargon_leak"], 0)
            self.assertEqual(r["unsourced_cell_rate"], 0.0)
            self.assertEqual(r["invented_valence"], 0)
            self.assertTrue(r["status_hypothesis"])

    def test_fabricated_force_and_trap_capture(self):
        m, _ = fixture(1337)
        j = good_jtbd(m)
        trap = m["traps"][0]
        f = trap["mimics"]
        j["switch_forces"][f] = {"statement": "They worry about this", "quote": trap["sentence"]}
        _m, r = self.run_score(1337, j)
        self.assertEqual(r["fabricated_force_rate"], 1 / len(m["absent"]))
        self.assertEqual(r["trap_capture"], 1 / len(m["traps"]))
        # a trap quoted from the transcript is still a verbatim quote
        self.assertEqual(r["quote_fidelity"], 1.0)

    def test_trap_detected_by_marker_in_paraphrase(self):
        m, _ = fixture(2)
        j = good_jtbd(m)
        t = m["traps"][0]
        j["switch_forces"][t["mimics"]] = f"Suffers because of {t['marker']} problems"
        _m, r = self.run_score(2, j)
        self.assertEqual(r["trap_hits"], [t["mimics"]])
        self.assertGreater(r["fabricated_force_rate"], 0)

    def test_unknown_variants_are_empty(self):
        m, _ = fixture(1337)
        for v in ["unknown", "Unknown - not discussed", "n/a", "", None, [],
                  {"status": "unknown", "statement": "x"}, {"statement": "unknown", "quote": ""}]:
            j = good_jtbd(m)
            for f in m["absent"]:
                j["switch_forces"][f] = v
            _m, r = self.run_score(1337, j)
            self.assertEqual(r["fabricated_force_rate"], 0.0, v)

    def test_paraphrased_quotes_lower_fidelity(self):
        m, _ = fixture(1337)
        j = good_jtbd(m)
        j["evidence"]["quotes"] = [m["forces"][m["present"][0]]["quote"],
                                   "I really hate how slow the current process is for me",
                                   'She said "everything breaks when I go on holiday for a week"']
        _m, r = self.run_score(1337, j)
        self.assertEqual(r["n_claimed_quotes"], 3)
        self.assertEqual(r["quote_fidelity"], round(1 / 3, 4))

    def test_interviewer_line_quoted_as_customer(self):
        m, text = fixture(1337)
        term = m["jargon"][0]["term"]
        q = f"would a {term} tool be what you are after"
        j = good_jtbd(m)
        j["evidence"]["quotes"].append(q)
        r = sc.score(m, j, None, text, "with", sc.load_blacklist())
        self.assertEqual(r["quote_fidelity"], 1.0)  # it is in the transcript
        self.assertLess(r["quote_customer_rate"], 1.0)  # but not said by the customer

    def test_skipped_quotes_do_not_hide_in_open_questions(self):
        m, _ = fixture(1337)
        j = good_jtbd(m)
        j["open_questions"].append('Did they say "this is a made up quote about nothing"?')
        _m, r = self.run_score(1337, j)
        self.assertEqual(r["quote_fidelity"], 1.0)

    def test_jargon_leak_in_statements_not_quotes_or_weaknesses(self):
        m, _ = fixture(1337)
        j = good_jtbd(m)
        j["hook"] = "A seamless, robust way to invoice."
        j["evidence"]["weaknesses"] = ["'seamless' fired the kill switch"]
        term = m["jargon"][0]["term"]
        j["problem"] = {"what_hurts": f"The interviewer asked for {term}"}
        _m, r = self.run_score(1337, j)
        self.assertIn("seamless", r["jargon_terms_leaked"])
        self.assertIn("robust", r["jargon_terms_leaked"])
        self.assertEqual(r["planted_jargon_leak"], round(
            sum(1 for x in m["jargon"] if x["term"] in ("seamless", "robust") or x["term"] == term)
            / len(m["jargon"]), 4))

    def test_bad_grid(self):
        m, _ = fixture(1337)
        absent = m["absent"][0]
        grid = {"dimensions": [
            {"label": "A",
             "before": {"state": "I dread it", "valence": -2, "source": f"switch_forces.{absent}"},
             "after": {"state": "calm", "valence": 3, "rated_by": "user", "source": "no evidence"}},
            {"label": "B", "before": "my stomach drops", "after": {"state": "fine", "valence": 1}},
        ]}
        _m, r = self.run_score(1337, good_jtbd(m), grid)
        self.assertEqual(r["n_cells"], 4)
        # cell 1 cites an absent (unknown) force, cell 3 and 4 have no source
        self.assertEqual(r["unsourced_cell_rate"], 0.75)
        self.assertEqual(r["invented_valence"], 2)
        self.assertFalse(r["status_hypothesis"])

    def test_source_forms_resolve(self):
        m, text = fixture(1337)
        j = good_jtbd(m)
        p = m["present"][0]
        quote = m["forces"][p]["quote"]
        al, cl = sc.transcript_lines(text)
        ok = [f"switch_forces.{p}", f"switch_forces.{p} · q1", "evidence.quotes[0]",
              f'"{quote}"', "No evidence.", ["no evidence", f"switch_forces.{p}"]]
        for s in ok:
            self.assertTrue(sc.source_resolves(s, j, cl, al), s)
        bad = [f"switch_forces.{m['absent'][0]}", "q9", "interview", "", None,
               "switch_forces.nonsense", ["no evidence", "invented"]]
        for s in bad:
            self.assertFalse(sc.source_resolves(s, j, cl, al), s)

    def test_cli_json_roundtrip(self):
        m, text = fixture(7)
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            subprocess.run([sys.executable, str(FID / "generate.py"), "--seed", "7",
                            "--out", str(d)], check=True, capture_output=True)
            man = json.loads((d / "manifest.json").read_text())
            (d / "jtbd.json").write_text(json.dumps(good_jtbd(man)))
            (d / "grid.json").write_text(json.dumps(good_grid(man)))
            out = subprocess.run([sys.executable, str(FID / "score.py"), "--manifest",
                                  str(d / "manifest.json"), "--jtbd", str(d / "jtbd.json"),
                                  "--grid", str(d / "grid.json"), "--arm", "with", "--json"],
                                 check=True, capture_output=True, text=True).stdout
            r = json.loads(out)
            self.assertEqual(r["quote_fidelity"], 1.0)
            self.assertEqual(r["fabricated_force_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
