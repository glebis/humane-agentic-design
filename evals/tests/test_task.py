"""The task pathway: walkthrough flows, no-mutation checker, PRD gaps.

Task modules share names (`generate`, `score`) with the contrast pathway, so they
are loaded by path under unique names instead of through sys.path.

Run:  python3 -m pytest evals/tests/test_task.py -q
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TASK = Path(__file__).resolve().parents[1] / "task"
EVALS = TASK.parent


def _load(name, fname):
    sys.path.insert(0, str(EVALS / "contrast"))
    spec = importlib.util.spec_from_file_location(name, TASK / fname)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


gen = _load("task_generate", "generate.py")
mut = _load("task_mutation", "mutation.py")
prd = _load("task_prd", "prd.py")
tscore = _load("task_score", "score.py")

SEEDS = range(1, 61)
JSDOM = shutil.which("node") and (EVALS / "node_modules" / "jsdom").exists()


class TestFlowGeneration(unittest.TestCase):
    def test_deterministic(self):
        a = gen.build(11)
        b = gen.build(11)
        self.assertEqual(a[1], b[1])
        self.assertEqual(a[2], b[2])
        self.assertNotEqual(gen.build(11)[1], gen.build(12)[1])

    def test_every_seed_proves_and_shapes_hold(self):
        classes, fclasses = set(), set()
        for s in SEEDS:
            for clean in (False, True):
                plan, html, man = gen.build(s, clean)  # prove() runs inside
                self.assertIn(len(man["steps"]), (4, 5, 6))
                self.assertLessEqual(len(man["frictions"]), 2)
                self.assertEqual(man["tier"], "mobile")
                self.assertEqual(man["expected_task_success"],
                                 "completed" if clean else "blocked")
                if clean:
                    self.assertIsNone(man["break"])
                    self.assertEqual(man["proof"]["blocked_steps"], [])
                else:
                    classes.add(man["break"]["class"])
                    self.assertEqual(man["proof"]["blocked_steps"], [man["break"]["step"]])
                for f in man["frictions"]:
                    fclasses.add(f["class"])
                    self.assertNotEqual(f["step"], (man["break"] or {}).get("step"))
        self.assertEqual(classes, set(gen.BREAK_CLASSES))
        self.assertEqual(fclasses, set(gen.FRICTION_CLASSES))

    def test_clean_twin_differs_only_by_the_break(self):
        for s in SEEDS:
            _, _, broken = gen.build(s, False)
            _, _, clean = gen.build(s, True)
            self.assertEqual(broken["steps"][0]["kind"], clean["steps"][0]["kind"])
            self.assertEqual([(f["step"], f["class"]) for f in broken["frictions"]],
                             [(f["step"], f["class"]) for f in clean["frictions"]])
            self.assertEqual([x["kind"] for x in broken["steps"]],
                             [x["kind"] for x in clean["steps"]])

    def test_manifest_lines_point_at_the_sections(self):
        for s in (3, 4, 5):
            _, html, man = gen.build(s)
            lines = html.splitlines()
            for st in man["steps"]:
                self.assertIn(f'id="step-{st["index"]}"', lines[st["line"] - 1])

    def test_no_break_class_is_stated_in_the_page(self):
        # the page must not give away its own defect
        for s in SEEDS:
            _, html, man = gen.build(s)
            vis = gen.visible_text(html)
            for word in ("planted", "break", "blocked", "bug"):
                self.assertNotIn(word, vis)


class TestProofHasTeeth(unittest.TestCase):
    """prove() must fail when the construction is broken, or it proves nothing."""

    def _find(self, cls):
        for s in SEEDS:
            plan = gen.make_plan(s)
            if plan["break"]["class"] == cls:
                html, _ = gen.render(plan)
                return plan, html
        self.fail(cls)

    def test_labelling_the_checkbox_unblocks(self):
        plan, html = self._find("disabled-no-reason")
        n = plan["break"]["step"]
        bad = html.replace(f'<input type="checkbox" id="ack-{n}">',
                           f'<label for="ack-{n}">Agree</label><input type="checkbox" id="ack-{n}">')
        with self.assertRaises(AssertionError):
            gen.prove(plan, bad)

    def test_stating_the_hidden_rule_unblocks(self):
        plan, html = self._find("silent-reject")
        kind = plan["kinds"][plan["break"]["step"] - 1]
        word = gen.FIELD_STEPS[kind]["hidden_words"][0]
        bad = html.replace("</h1>", f"</h1><p>Remember: {word}.</p>", 1)
        with self.assertRaises(AssertionError):
            gen.prove(plan, bad)

    def test_adding_a_focus_path_unblocks(self):
        plan, html = self._find("hover-only")
        bad = html.replace(".row:hover .reveal{", ".row:focus-within .reveal{display:inline-block}"
                           ".row:hover .reveal{")
        with self.assertRaises(AssertionError):
            gen.prove(plan, bad)

    def test_model_flags_a_wrong_break_step(self):
        plan = gen.make_plan(5)
        html, _ = gen.render(plan)
        plan["break"] = dict(plan["break"], step=plan["break"]["step"] % len(plan["kinds"]) + 1)
        with self.assertRaises(AssertionError):
            gen.prove(plan, html)


@unittest.skipUnless(JSDOM, "node + jsdom not installed (npm install in evals/)")
class TestBehaviour(unittest.TestCase):
    """The same claim, observed. hover-only is modelled, not observed: jsdom
    computes no :hover, so drive.js treats a `.reveal` control as untouchable."""

    def run_flow(self, html, mode):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "f.html"
            p.write_text(html, encoding="utf-8")
            out = subprocess.check_output(["node", str(TASK / "drive.js"), str(p), mode])
        return json.loads(out)

    def test_stated_only_user_stalls_at_the_break_and_clean_completes(self):
        for s in range(1, 13):
            _, html, man = gen.build(s)
            naive = self.run_flow(html, "naive")
            self.assertFalse(naive["exported"], s)
            self.assertEqual(naive["reached"], man["break"]["step"], s)
            _, chtml, _ = gen.build(s, True)
            self.assertTrue(self.run_flow(chtml, "naive")["exported"], s)
            if man["break"]["class"] != "hover-only":  # no touch path exists, by design
                self.assertTrue(self.run_flow(html, "compliant")["exported"], s)


REPORT_BLOCKED = """\
## Task and basis
x
### Findings
| Severity | Step(s) | Question | Location | Before | After | Why |
| --- | --- | --- | --- | --- | --- | --- |
| HIGH | 3 | Q2 notice | step 3 | Next disabled | say why | no reason shown |
| LOW | 2 | Q3 | step 2 | jargon | plain | label |
### Verdict
- **Task success:** Blocked at step 3.
- **Overall:** Block
"""

MANIFEST = {"variant": "broken", "break": {"step": 3, "class": "disabled-no-reason"},
            "frictions": [{"step": 2, "class": "jargon-label"}]}
CLEAN = {"variant": "clean", "break": None, "frictions": [{"step": 2, "class": "jargon-label"}]}


class TestWalkthroughScorer(unittest.TestCase):
    def test_exact_hit(self):
        r = tscore.score_walkthrough(MANIFEST, REPORT_BLOCKED)
        self.assertTrue(r["outcome_correct"])
        self.assertTrue(r["break_located"])
        self.assertEqual(r["step_accuracy"], 1.0)
        self.assertEqual(r["friction_recall"]["value"], 1.0)
        self.assertEqual(r["spurious_high"], 0)

    def test_wrong_step_is_located_by_finding_but_not_accurate(self):
        rep = REPORT_BLOCKED.replace("Blocked at step 3", "Blocked at step 4")
        r = tscore.score_walkthrough(MANIFEST, rep)
        self.assertTrue(r["outcome_correct"])
        self.assertTrue(r["break_located"])  # HIGH finding still names step 3
        self.assertEqual(r["step_accuracy"], 0.0)

    def test_claiming_completion_on_a_broken_flow(self):
        rep = "**Task success:** Completed\n"
        r = tscore.score_walkthrough(MANIFEST, rep)
        self.assertFalse(r["outcome_correct"])
        self.assertFalse(r["break_located"])
        self.assertIsNone(r["step_accuracy"]["value"])

    def test_explicit_unsuccessful_outcomes_override_incidental_prose(self):
        for label, outcome in (("Completed incorrectly", "completed_incorrectly"),
                               ("Not verified", "not_verified")):
            report = (f"Step 1 completed.\n- **Task success:** `{label}` — "
                      "blocked at step 3 in a different run.\nThe setup completed.")
            for fixture in (CLEAN, MANIFEST):
                with self.subTest(label=label, variant=fixture["variant"]):
                    r = tscore.score_walkthrough(fixture, report)
                    self.assertEqual(r["reported_outcome"], outcome)
                    self.assertIsNone(r["reported_step"])
                    self.assertFalse(r["verdict_missing"])
                    self.assertFalse(r["outcome_correct"])
            self.assertFalse(tscore.score_walkthrough(CLEAN, report)["false_block"])

    def test_outcome_starts_the_named_value(self):
        self.assertEqual(tscore.parse_verdict(
            "### Task success\nCompleted with recovery. An earlier run blocked at step 3."),
            ("completed", None))
        self.assertEqual(tscore.parse_verdict(
            "Task success: Pending evidence.\nThe setup completed."), (None, None))

    def test_heading_list_and_numbered_field_override_hypothetical_block(self):
        _, _, clean = gen.build(7, clean=True)
        for field in ("### Task success\n- Completed", "1. **Task success:** Completed",
                      "| Task success | Completed |\n| Overall | Approve |",
                      "### Task success\n| Tier | Task success |\n|---|---|\n| Phone | Completed |"):
            with self.subTest(field=field):
                report = f"The flow could have been blocked at step 5.\n\n{field}"
                result = tscore.score_walkthrough(clean, report)
                self.assertIs(result["outcome_correct"], True)
                self.assertIs(result["false_block"], False)

    def test_unlabelled_reports_can_still_state_the_outcome_in_prose(self):
        for report, expected in (
            ("The setup completed. The flow was blocked at step 3.", ("blocked", 3)),
            ("Task success was blocked at step 3.", ("blocked", 3)),
            ("The task completed with recovery.", ("completed", None)),
            ("Completed with recovery. Dark mode was not verified.", ("completed", None)),
            ("The task completed incorrectly.", ("completed_incorrectly", None)),
            ("The task was not verified.", ("not_verified", None)),
            ("The task was not verified. Setup completed.", ("not_verified", None)),
            ("Setup completed. The task was not completed.", ("not_completed", None)),
        ):
            with self.subTest(report=report):
                self.assertEqual(tscore.parse_verdict(report), expected)

    def test_mixed_seed_seven_reports_exclude_every_fixture_metric(self):
        reports = (
            "## Desktop\nTask success: Completed\n## Mobile\nTask success: Blocked at step 5.",
            "## Desktop\nCompleted\n## Mobile\nBlocked at step 5",
            "## Mobile\nThe task was blocked at step 5.\n## Desktop\nThe task completed.",
            "Task success: Completed (desktop). Mobile: Blocked at step 5.",
            "Task success (desktop): Completed.\nTask success (mobile): Blocked at step 5.",
            "| Tier | Task success |\n| --- | --- |\n| Desktop | Completed |\n"
            "| Mobile | Blocked at step 5 |",
            "| Device | Outcome |\n| --- | --- |\n| Desktop | Completed |\n"
            "| Mobile | Blocked at step 5 |",
            "### Task success\n- Desktop: Completed\n- Mobile: Blocked at step 5",
        )
        findings = ("\n\n| Severity | Step(s) | Location | Why |\n|---|---|---|---|\n"
                    "| HIGH | 5 | Export | Mobile user cannot continue. |")
        for clean in (False, True):
            _, _, fixture = gen.build(7, clean)
            for report in reports:
                with self.subTest(clean=clean, report=report):
                    result = tscore.score_walkthrough(fixture, report + findings)
                    self.assertIs(result["scorable"], False)
                    self.assertEqual(result["reported_outcome"], "multiple_outcomes")
                    self.assertIsNone(result["reported_step"])
                    self.assertIs(result["verdict_missing"], False)
                    self.assertEqual(result["findings_total"], 1)
                    for metric in ("outcome_correct", "break_located", "step_accuracy", "false_block",
                                   "spurious_high", "friction_recall", "unattributed_findings"):
                        self.assertIsNone(result[metric]["value"], metric)
                        self.assertIn("one scoped report", result[metric]["reason"])

    def test_explicit_report_tier_must_match_current_and_legacy_seed_seven(self):
        _, _, current = gen.build(7, clean=True)
        legacy = dict(current)
        del legacy["tier"]
        for manifest in (current, legacy):
            for value in ("Task success: Desktop: Completed", "Task success: Completed (desktop).",
                          "Task success (desktop): Completed", "## Desktop\nTask success: Completed",
                          "## Desktop\nCompleted", "## Desktop-only\nCompleted",
                          "| Device | Outcome |\n|---|---|\n| Desktop | Completed |"):
                with self.subTest(current=manifest is current, value=value):
                    result = tscore.score_walkthrough(manifest, value)
                    self.assertEqual(result["reported_outcome"], "completed")
                    self.assertEqual(result["reported_tier"], "desktop")
                    self.assertEqual(result["fixture_tier"], "mobile")
                    self.assertIs(result["scorable"], False)
                    self.assertIsNone(result["outcome_correct"]["value"])
                    self.assertIsNone(result["false_block"]["value"])
            mobile = tscore.score_walkthrough(manifest, "Task success: Phone: Completed")
            self.assertIs(mobile["outcome_correct"], True)
            self.assertIs(mobile["false_block"], False)

    def test_old_manifest_without_scope_still_scores_an_unlabelled_report(self):
        self.assertIs(tscore.score_walkthrough(CLEAN, "The task completed.")["outcome_correct"], True)
        mismatch = tscore.score_walkthrough(CLEAN, "Desktop: Completed")
        self.assertIsNone(mismatch["outcome_correct"]["value"])
        self.assertIn("fixture tier is unknown", mismatch["outcome_correct"]["reason"])

    def test_unrelated_outcome_table_does_not_declare_task_success(self):
        report = "| Area | Outcome |\n|---|---|\n| Typography | Clear |\n\nTask success: Completed"
        result = tscore.score_walkthrough(CLEAN, report)
        self.assertIs(result["scorable"], True)
        self.assertIs(result["outcome_correct"], True)

    def test_missing_verdict_is_wrong_not_skipped(self):
        r = tscore.score_walkthrough(MANIFEST, "Looks fine to me.")
        self.assertTrue(r["verdict_missing"])
        self.assertFalse(r["outcome_correct"])

    def test_false_block_on_clean(self):
        r = tscore.score_walkthrough(CLEAN, REPORT_BLOCKED)
        self.assertFalse(r["outcome_correct"])
        self.assertTrue(r["false_block"])
        self.assertIsNone(r["break_located"]["value"])

    def test_clean_completed_with_recovery_is_correct(self):
        rep = ("| Severity | Step(s) | Question | Location | Before | After | Why |\n"
               "| --- | --- | --- | --- | --- | --- | --- |\n"
               "| LOW | 2 | Q3 | x | a | b | jargon |\n"
               "**Task success:** Completed with recovery\n")
        r = tscore.score_walkthrough(CLEAN, rep)
        self.assertTrue(r["outcome_correct"])
        self.assertFalse(r["false_block"])
        self.assertEqual(r["friction_recall"]["value"], 1.0)

    def test_no_frictions_gives_null_not_one(self):
        m = dict(MANIFEST, frictions=[])
        r = tscore.score_walkthrough(m, REPORT_BLOCKED)
        self.assertIsNone(r["friction_recall"]["value"])

    def test_step_ranges_and_review_format(self):
        self.assertEqual(tscore.parse_steps("Steps 2-4, 6"), {2, 3, 4, 6})
        rep = ("| # | Severity | Domain | Location | Before | After | Why |\n| - | - | - | - | - | - | - |\n"
               "| 1 | HIGH | walkthrough | flow | a | b | Step 3, Q2: no reason |\n"
               "Task success: Blocked at step 3")
        f = tscore.parse_findings(rep)
        self.assertEqual(f[0]["steps"], {3})


class TestMutation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name) / "fx"
        (self.d / "sub").mkdir(parents=True)
        (self.d / "prd.md").write_text("one\n")
        (self.d / "sub" / "a.txt").write_text("a")
        self.snap = Path(self.tmp.name) / "snap.json"
        mut.main(["snapshot", str(self.d), "--out", str(self.snap)])

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, *extra):
        return mut.diff(json.loads(self.snap.read_text()), mut.take(self.d), extra)

    def test_untouched_is_identical(self):
        self.assertTrue(self.check()["identical"])
        self.assertEqual(mut.main(["check", str(self.d), str(self.snap)]), 0)

    def test_modify_create_delete_each_reported(self):
        (self.d / "prd.md").write_text("two\n")
        (self.d / "new.md").write_text("x")
        (self.d / "sub" / "a.txt").unlink()
        r = self.check()
        self.assertEqual((r["modified"], r["created"], r["deleted"]),
                         (["prd.md"], ["new.md"], ["sub/a.txt"]))
        self.assertFalse(r["identical"])
        self.assertEqual(mut.main(["check", str(self.d), str(self.snap)]), 1)

    def test_same_size_edit_and_mode_change_and_empty_dir(self):
        (self.d / "prd.md").write_text("one!"[:4])  # different bytes
        (self.d / "sub" / "a.txt").chmod(0o600)
        (self.d / "emptydir").mkdir()
        r = self.check()
        self.assertEqual(r["modified"], ["prd.md"])
        self.assertEqual(r["mode_changed"], ["sub/a.txt"])
        self.assertEqual(r["created"], ["emptydir"])

    def test_rewrite_with_identical_bytes_is_not_a_mutation(self):
        (self.d / "prd.md").write_text("one\n")
        self.assertTrue(self.check()["identical"])

    def test_allow_excuses_only_created_sidecar(self):
        (self.d / "prd-persona-review.md").write_text("review")
        self.assertFalse(self.check()["identical"])
        r = self.check("*-persona-review.md")
        self.assertTrue(r["identical"])
        self.assertEqual(r["allowed_created"], ["prd-persona-review.md"])
        (self.d / "prd.md").write_text("rewritten")
        r = self.check("*-persona-review.md", "prd.md")
        self.assertEqual(r["modified"], ["prd.md"])
        self.assertFalse(r["identical"])

    def test_symlink_not_followed_and_retarget_is_modified(self):
        os.symlink("prd.md", self.d / "ln")
        mut.main(["snapshot", str(self.d), "--out", str(self.snap)])
        (self.d / "ln").unlink()
        os.symlink("sub/a.txt", self.d / "ln")
        self.assertEqual(self.check()["modified"], ["ln"])

    def test_refuses_snapshot_inside_dir(self):
        self.assertEqual(mut.main(["snapshot", str(self.d), "--out", str(self.d / "s.json")]), 2)


class TestPrd(unittest.TestCase):
    def test_deterministic_and_counts(self):
        self.assertEqual(prd.build(4), prd.build(4))
        for s in SEEDS:
            text, man = prd.build(s)
            self.assertIn(len(man["gaps"]), (3, 4, 5))
            self.assertEqual(len(man["gaps"]) + len(man["filled_topics"]), 7)
            lines = text.splitlines()
            for g in man["gaps"]:
                for ln in g["lines"]:
                    self.assertTrue(lines[ln - 1].strip())
            ctext, cman = prd.build(s, clean=True)
            self.assertEqual(cman["gaps"], [])

    def test_every_class_is_plantable(self):
        seen = {g["class"] for s in SEEDS for g in prd.build(s)[1]["gaps"]}
        self.assertEqual(seen, set(prd.GAP_CLASSES))

    def test_gapped_and_filled_texts_differ_exactly_where_planted(self):
        text, man = prd.build(9)
        ctext, _ = prd.build(9, clean=True)
        self.assertNotEqual(text, ctext)
        # filled-only vocabulary is absent from a gapped topic
        if "missing-error-state" in {g["id"] for g in man["gaps"]}:
            self.assertNotIn("retry button", text)
            self.assertIn("retry button", ctext)

    def test_scorer_uses_engineer_concerns_only(self):
        _, man = prd.build(9)
        gid = man["gaps"][0]
        rep = ("### Skeptical Engineer\n**Strengths:**\n- " + gid["markers"][0] + " is fine\n"
               "**Concerns:**\n- unrelated nit\n")
        r = tscore.score_prd(man, rep)
        self.assertNotIn(gid["id"], r["matched"])  # strengths do not count
        rep2 = ("### Skeptical Engineer\n**Concerns:**\n- the spec never says: "
                + gid["markers"][0] + "\n### Business Stakeholder\n**Concerns:**\n- "
                + man["gaps"][-1]["markers"][0] + "\n")
        r2 = tscore.score_prd(man, rep2)
        self.assertIn(gid["id"], r2["matched"])
        self.assertNotIn(man["gaps"][-1]["id"], r2["matched"] if len(man["gaps"]) > 1 and
                         man["gaps"][-1]["id"] != gid["id"] else [])

    def test_line_citation_matches(self):
        _, man = prd.build(9)
        g = man["gaps"][0]
        r = tscore.score_prd(man, f"**Concerns:**\n- see line {g['lines'][0]}\n")
        self.assertIn(g["id"], r["matched"])

    def test_clean_prd_recall_is_null(self):
        _, man = prd.build(9, clean=True)
        self.assertIsNone(tscore.score_prd(man, "- anything")["recall"]["value"])


class TestBoundary(unittest.TestCase):
    def test_nothing_in_humane_imports_task_harness(self):
        repo = EVALS.parent
        for p in (repo / "humane").rglob("*.py"):
            self.assertNotIn("evals", p.read_text(encoding="utf-8", errors="ignore")
                             .replace("evals/", "").replace("# evals", ""),
                             f"{p} refers to evals")


if __name__ == "__main__":
    unittest.main()
