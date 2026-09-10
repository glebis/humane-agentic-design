"""Tests for the read-only typography filter. Stdlib only."""

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "typography.py"
FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPT.parent))
import typography  # noqa: E402


class MechanicalRuleTests(unittest.TestCase):
    def test_english_fixture_only_changes_high_confidence_spacing(self):
        source = (FIXTURES / "en_input.txt").read_text()
        expected = (FIXTURES / "en_expected.txt").read_text()
        actual, applied = typography.format_mechanical(source, "en")
        self.assertEqual(actual, expected)
        self.assertEqual({item.rule for item in applied},
                         {"title-name-space", "number-unit-space", "number-percent-space"})
        self.assertIn("20%", actual)
        self.assertIn("—", actual)     # Dash identity/spacing is authorial.

    def test_russian_fixture_protects_short_words_percent_units_and_initials(self):
        source = (FIXTURES / "ru_input.txt").read_text()
        expected = (FIXTURES / "ru_expected.txt").read_text()
        actual, applied = typography.format_mechanical(source, "ru")
        self.assertEqual(actual, expected)
        rules = {item.rule for item in applied}
        self.assertTrue({"short-word-space", "number-percent-space",
                         "number-unit-space", "initial-name-space"} <= rules)
        self.assertIn("без знания", actual)  # Broader short-word policy is editorial.

    def test_removes_space_before_punctuation_outside_protected_spans(self):
        actual, applied = typography.format_mechanical("Hello , world ! `code ;`", "en")
        self.assertEqual(actual, "Hello, world! `code ;`")
        self.assertEqual({item.rule for item in applied}, {"space-before-punctuation"})

    def test_removes_only_known_invisible_characters_and_trailing_space(self):
        source = "\ufeffAlpha\u200b beta  \n"
        actual, applied = typography.format_mechanical(source, "en")
        self.assertEqual(actual, "Alpha beta\n")
        self.assertEqual(len(applied), 3)

    def test_protects_markdown_code_urls_destinations_and_placeholders(self):
        source = (
            "Use 2 kg outside and `2 kg teh —` inside.\n"
            "```text\nDr. Smith has 3 kg  \n```\n"
            "Visit https://example.test/5 kg or [label](path/4 kg). {{ 6 kg }}\n"
        )
        actual, _ = typography.format_mechanical(source, "en")
        self.assertIn("2\u00a0kg outside", actual)
        self.assertIn("`2 kg teh —`", actual)
        self.assertIn("Dr. Smith has 3 kg  ", actual)
        self.assertIn("https://example.test/5 kg", actual)
        self.assertIn("[label](path/4 kg)", actual)
        self.assertIn("{{ 6 kg }}", actual)


class SeparationTests(unittest.TestCase):
    def test_report_separates_mechanical_from_editorial(self):
        result = typography.report("Dr. Smith has 2 kg — teh teh ✨", "en", "chicago")
        mechanical = {item["rule"] for item in result["mechanical"]}
        editorial = {item["rule"] for item in result["editorial"]}
        self.assertEqual(mechanical, {"title-name-space", "number-unit-space"})
        self.assertTrue({"dash-style", "spelling", "repeated-word",
                         "suspicious-symbol"} <= editorial)
        self.assertTrue(all(item["replacement"] is None for item in result["editorial"]))

    def test_encoding_artifacts_are_reported_but_not_guessed(self):
        source = r"broken â€” text &nbsp; and � and \u00A0"
        actual, _ = typography.format_mechanical(source, "en")
        self.assertEqual(actual, source)
        findings = typography.editorial_findings(source, "en", "new-harts")
        self.assertEqual([item.rule for item in findings],
                         ["encoding-artifact", "encoding-artifact", "encoding-artifact",
                          "encoding-artifact"])

    def test_standard_is_named_in_dash_advice(self):
        finding = typography.editorial_findings("one — two", "en", "ap")[0]
        self.assertIn("ap", finding.message)


class CliTests(unittest.TestCase):
    def run_cli(self, *args, input_text=None):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args], input=input_text, text=True,
            capture_output=True, check=False,
        )

    def test_check_json_and_exit_one_for_mechanical_findings(self):
        proc = self.run_cli("check", "-", "--language", "en", "--standard", "chicago",
                            input_text="Dr. Smith carried 5 kg.")
        self.assertEqual(proc.returncode, 1)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["summary"], {"mechanical": 2, "editorial": 0})

    def test_check_exit_zero_when_only_editorial_review_remains(self):
        proc = self.run_cli("check", "-", "--language", "en", "--standard", "ap",
                            input_text="Maybe — maybe ✨")
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(json.loads(proc.stdout)["summary"],
                         {"mechanical": 0, "editorial": 2})

    def test_format_stdout_text_stderr_diagnostics_and_source_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "copy.txt"
            original = "Dr. Smith: 4 kg — teh.\n"
            path.write_text(original)
            proc = self.run_cli("format", str(path), "--language", "en",
                                "--standard", "chicago")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout, "Dr.\u00a0Smith: 4\u00a0kg — teh.\n")
            self.assertEqual(path.read_text(), original)
            diagnostic = json.loads(proc.stderr)
            self.assertEqual(diagnostic["applied_mechanical"], 2)
            self.assertEqual({item["rule"] for item in diagnostic["editorial"]},
                             {"dash-style", "spelling"})

    def test_documented_options_before_source_order(self):
        proc = self.run_cli("check", "--language", "en", "--standard", "chicago",
                            str(FIXTURES / "en_expected.txt"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["summary"]["mechanical"], 0)

    def test_rejects_standard_from_other_language(self):
        proc = self.run_cli("check", "-", "--language", "ru", "--standard", "chicago",
                            input_text="Текст")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("not valid for ru", proc.stderr)

    def test_accepts_documented_russian_standard(self):
        proc = self.run_cli("check", "-", "--language", "ru", "--standard", "lopatin",
                            input_text="Текст")
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_language_and_standard_are_required(self):
        proc = self.run_cli("check", "-", input_text="text")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("--language", proc.stderr)
        self.assertIn("--standard", proc.stderr)


if __name__ == "__main__":
    unittest.main()
