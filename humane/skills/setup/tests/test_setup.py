"""Tests for humane setup. Stdlib unittest, no network, nothing installed."""

import json
import pathlib
import sys
import tempfile
import unittest
import unittest.mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import humane_setup as hs  # noqa: E402


class ConfigResolutionTests(unittest.TestCase):
    """Precedence: project > global > env > built-in default."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self.tmp.name)
        self.global_cfg = self.d / "global.json"
        self._patch = unittest.mock.patch.object(hs, "GLOBAL_CONFIG", self.global_cfg)
        self._patch.start()

    def test_publication_and_figure_have_distinct_project_paths(self):
        for kind, prefix in [('data-visualisation', 'figure'), ('editorial-design', 'publication')]:
            path = hs.artifact_path('study', kind, config={'artifact_root': {'value': 'proofs'}}, project_dir=self.d)
            self.assertEqual(path, self.d.resolve() / 'proofs' / (prefix + '-study'))

    def tearDown(self):
        self._patch.stop()
        self.tmp.cleanup()

    def _clear_env(self):
        return unittest.mock.patch.dict(
            hs.os.environ, {v[0]: "" for v in hs.SETTINGS.values()}, clear=False)

    def test_defaults_when_nothing_is_set(self):
        with self._clear_env():
            cfg = hs.resolve_config(self.d)
        self.assertEqual(cfg["corpus_root"]["value"], "~/jtbd")
        self.assertEqual(cfg["corpus_root"]["source"], "default")

    def test_env_beats_default(self):
        with unittest.mock.patch.dict(hs.os.environ, {"HUMANE_CORPUS_ROOT": "/env/jtbd"}):
            cfg = hs.resolve_config(self.d)
        self.assertEqual(cfg["corpus_root"]["value"], "/env/jtbd")
        self.assertEqual(cfg["corpus_root"]["source"], "$HUMANE_CORPUS_ROOT")

    def test_global_beats_env(self):
        self.global_cfg.write_text(json.dumps({"corpus_root": "/global/jtbd"}))
        with unittest.mock.patch.dict(hs.os.environ, {"HUMANE_CORPUS_ROOT": "/env/jtbd"}):
            cfg = hs.resolve_config(self.d)
        self.assertEqual(cfg["corpus_root"]["value"], "/global/jtbd")

    def test_project_beats_global_and_env(self):
        self.global_cfg.write_text(json.dumps({"corpus_root": "/global/jtbd"}))
        (self.d / hs.PROJECT_CONFIG).write_text(json.dumps({"corpus_root": "./research"}))
        with unittest.mock.patch.dict(hs.os.environ, {"HUMANE_CORPUS_ROOT": "/env/jtbd"}):
            cfg = hs.resolve_config(self.d)
        self.assertEqual(cfg["corpus_root"]["value"], "./research")
        self.assertEqual(cfg["corpus_root"]["source"], hs.PROJECT_CONFIG)

    def test_layers_mix_per_key(self):
        """A project file setting one key must not shadow the others."""
        self.global_cfg.write_text(json.dumps({"language": "ru"}))
        (self.d / hs.PROJECT_CONFIG).write_text(json.dumps({"corpus_root": "./r"}))
        with self._clear_env():
            cfg = hs.resolve_config(self.d)
        self.assertEqual(cfg["corpus_root"]["source"], hs.PROJECT_CONFIG)
        self.assertEqual(cfg["language"]["value"], "ru")
        self.assertEqual(cfg["token_base"]["source"], "default")

    def test_malformed_config_is_ignored_not_fatal(self):
        self.global_cfg.write_text("{ this is not json")
        with self._clear_env():
            cfg = hs.resolve_config(self.d)
        self.assertEqual(cfg["corpus_root"]["source"], "default")

    def test_browser_tool_env_beats_default(self):
        with unittest.mock.patch.dict(hs.os.environ, {"HUMANE_BROWSER_TOOL": "host"}):
            cfg = hs.resolve_config(self.d)
        self.assertEqual(cfg["browser_tool"]["value"], "host")
        self.assertEqual(cfg["browser_tool"]["source"], "$HUMANE_BROWSER_TOOL")

    def test_non_object_config_is_ignored(self):
        self.global_cfg.write_text("[1, 2, 3]")
        with self._clear_env():
            self.assertEqual(hs.resolve_config(self.d)["language"]["value"], "en")


class ConfigWriteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self.tmp.name)
        self._patch = unittest.mock.patch.object(hs, "GLOBAL_CONFIG", self.d / "g.json")
        self._patch.start()

    def tearDown(self):
        self._patch.stop()
        self.tmp.cleanup()

    def test_write_global_and_read_back(self):
        hs.write_config({"language": "ru"}, scope="global", project_dir=self.d)
        self.assertEqual(hs.resolve_config(self.d)["language"]["value"], "ru")

    def test_write_merges_rather_than_replaces(self):
        hs.write_config({"language": "ru"}, "global", self.d)
        hs.write_config({"task_export": "beads"}, "global", self.d)
        cfg = hs.resolve_config(self.d)
        self.assertEqual(cfg["language"]["value"], "ru")
        self.assertEqual(cfg["task_export"]["value"], "beads")

    def test_write_browser_tool_and_read_back(self):
        hs.write_config({"browser_tool": "agent-browser"}, scope="global", project_dir=self.d)
        self.assertEqual(hs.resolve_config(self.d)["browser_tool"]["value"], "agent-browser")

    def test_write_project_scope(self):
        path = hs.write_config({"corpus_root": "./r"}, "project", self.d)
        self.assertTrue(path.endswith(hs.PROJECT_CONFIG))
        self.assertEqual(hs.resolve_config(self.d)["corpus_root"]["value"], "./r")

    def test_unknown_setting_is_refused(self):
        """A typo must not be silently persisted as dead config."""
        with self.assertRaises(ValueError) as ctx:
            hs.write_config({"corpse_root": "/x"}, "global", self.d)
        self.assertIn("corpse_root", str(ctx.exception))

    def test_write_refuses_to_clobber_an_unparseable_file(self):
        """Merging into {} would write a clean file over the user's broken one,
        discarding settings this call never mentioned."""
        broken = self.d / "g.json"
        broken.write_text('{"language": "ru",}')  # trailing comma
        with self.assertRaises(ValueError) as ctx:
            hs.write_config({"task_export": "beads"}, "global", self.d)
        self.assertIn("refusing to write", str(ctx.exception))
        # The original bytes survive untouched.
        self.assertEqual(broken.read_text(), '{"language": "ru",}')


class MalformedConfigTests(unittest.TestCase):
    """A config file that exists but will not parse is not the same thing as no
    config file. Reverting to defaults without a word is the failure mode that
    makes `doctor` untrustworthy: it prints `source: default` for a setting the
    user believes they set."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self.tmp.name)
        self.global_cfg = self.d / "global.json"
        self._patch = unittest.mock.patch.object(hs, "GLOBAL_CONFIG", self.global_cfg)
        self._patch.start()

    def tearDown(self):
        self._patch.stop()
        self.tmp.cleanup()

    def test_absent_file_is_not_a_problem(self):
        self.assertEqual(hs.config_problems(self.d), [])

    def test_invalid_json_is_reported_with_path_and_reason(self):
        self.global_cfg.write_text('{"language": "ru",}')
        problems = hs.config_problems(self.d)
        self.assertEqual(len(problems), 1)
        self.assertIn("global.json", problems[0]["path"])
        self.assertIn("invalid JSON", problems[0]["reason"])

    def test_non_object_top_level_is_reported(self):
        self.global_cfg.write_text('["not", "an", "object"]')
        self.assertIn("expected an object", hs.config_problems(self.d)[0]["reason"])

    def test_resolved_values_are_marked_suspect(self):
        self.global_cfg.write_text("{oops")
        cfg = hs.resolve_config(self.d)
        for key in hs.SETTINGS:
            self.assertTrue(cfg[key].get("suspect"), key)

    def test_clean_config_marks_nothing_suspect(self):
        self.global_cfg.write_text('{"language": "ru"}')
        cfg = hs.resolve_config(self.d)
        self.assertFalse(cfg["language"].get("suspect"))

    def test_doctor_carries_the_problem_into_its_report_and_render(self):
        (self.d / hs.PROJECT_CONFIG).write_text("{broken")
        report = hs.doctor(self.d)
        self.assertEqual(len(report["problems"]), 1)
        out = hs.render(report)
        self.assertIn("exists but", out)
        self.assertIn("suspect", out)

    def test_config_keys_stay_exactly_the_settings(self):
        """Problems live on the report, never inside the settings map."""
        self.global_cfg.write_text("{broken")
        self.assertEqual(set(hs.resolve_config(self.d)), set(hs.SETTINGS))

    def test_non_utf8_config_is_reported_not_a_crash(self):
        """read_text decodes before json sees the bytes, so a UTF-16 file raised
        UnicodeDecodeError straight out of the doctor — the one command whose
        job is to explain a broken setup."""
        self.global_cfg.write_bytes(b"\xff\xfe{\x00}\x00")
        problems = hs.config_problems(self.d)
        self.assertEqual(len(problems), 1)
        self.assertIn("UTF-8", problems[0]["reason"])


class ImageBackendCheckTests(unittest.TestCase):
    """The doctor must judge the backend the user *chose*, not merely whether
    any backend exists."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _cfg(self, value, source="humane.json"):
        cfg = {k: {"value": v[1], "source": "default"} for k, v in hs.SETTINGS.items()}
        cfg["image_backend"] = {"value": value, "source": source}
        return cfg

    def test_configured_backend_missing_is_reported_missing(self):
        with unittest.mock.patch.object(
                hs, "_probe_backends",
                lambda project_dir=None: ({"gpt-image-2": "/g"}, "test")):
            check = hs.check_image_backend(self._cfg("nano-banana"), self.d)
        # Reporting ok here tells the user their setup is fine right up until
        # the run reaches for a backend that is not installed. It stays
        # `optional` (brand-illustrate still writes prompts.md), but it must not
        # read as a clean check.
        self.assertEqual(check["state"], "optional")
        self.assertIn("nano-banana", check["detail"])
        self.assertIn("humane.json", check["detail"])

    def test_configured_backend_present_is_ok_and_named(self):
        with unittest.mock.patch.object(
                hs, "_probe_backends",
                lambda project_dir=None: ({"nano-banana": "/n"}, "test")):
            check = hs.check_image_backend(self._cfg("nano-banana"), self.d)
        self.assertEqual(check["state"], "ok")
        self.assertIn("nano-banana selected", check["detail"])

    def test_alias_configured_backend_is_normalized(self):
        with unittest.mock.patch.object(
                hs, "_probe_backends",
                lambda project_dir=None: ({"gpt-image-2": "/g"}, "test")):
            check = hs.check_image_backend(self._cfg("gpt-image-2.5"), self.d)
        self.assertEqual(check["state"], "ok")

    def test_auto_accepts_whatever_is_installed(self):
        with unittest.mock.patch.object(
                hs, "_probe_backends",
                lambda project_dir=None: ({"gpt-image-2": "/g"}, "test")):
            self.assertEqual(
                hs.check_image_backend(self._cfg("auto", "default"), self.d)["state"], "ok")

    def test_a_configured_path_form_is_matched_on_its_name(self):
        with unittest.mock.patch.object(
                hs, "_probe_backends",
                lambda project_dir=None: ({"nano-banana": "/n"}, "test")):
            self.assertEqual(
                hs.check_image_backend(self._cfg("nano-banana:/n/script.py"),
                                       self.d)["state"], "ok")

    def test_no_backend_at_all_is_still_optional(self):
        with unittest.mock.patch.object(
                hs, "_probe_backends", lambda project_dir=None: ({}, "test")):
            self.assertEqual(
                hs.check_image_backend(self._cfg("auto", "default"), self.d)["state"],
                "optional")


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _cfg(self, **over):
        cfg = {k: {"value": v[1], "source": "default"} for k, v in hs.SETTINGS.items()}
        for k, v in over.items():
            cfg[k] = {"value": v, "source": "test"}
        return cfg

    def test_corpus_missing_dir(self):
        c = hs.check_corpus(self._cfg(corpus_root=str(self.d / "nope")))
        self.assertEqual(c["state"], "optional")
        self.assertIn("humane:jtbd", c["fix"])

    def test_corpus_present_but_empty(self):
        c = hs.check_corpus(self._cfg(corpus_root=str(self.d)))
        self.assertEqual(c["state"], "optional")
        self.assertIn("no jtbd.json", c["detail"])

    def test_corpus_counts_bundles(self):
        for name in ("a", "b"):
            (self.d / name).mkdir()
            (self.d / name / "jtbd.json").write_text("{}")
        (self.d / "not-a-bundle").mkdir()
        c = hs.check_corpus(self._cfg(corpus_root=str(self.d)))
        self.assertEqual(c["state"], "ok")
        self.assertIn("2 bundle", c["detail"])

    def test_token_base_found(self):
        base = self.d / "base.tokens.json"
        base.write_text("{}")
        self.assertEqual(hs.check_tokens(self._cfg(token_base=str(base)))["state"], "ok")

    def test_project_tokens_detected(self):
        (self.d / "design.tokens.json").write_text("{}")
        self.assertEqual(hs.check_project_tokens(self.d)["state"], "ok")

    def test_project_tokens_absent_suggests_setup(self):
        c = hs.check_project_tokens(self.d)
        self.assertEqual(c["state"], "optional")
        self.assertIn("setup-edit", c["fix"])

    def test_task_export_none_is_ok(self):
        self.assertEqual(hs.check_task_export(self._cfg(task_export="none"))["state"], "ok")

    def test_task_export_unknown_target(self):
        c = hs.check_task_export(self._cfg(task_export="jira"))
        self.assertEqual(c["state"], "optional")
        self.assertIn("jira", c["detail"])

    def test_task_export_missing_cli(self):
        with unittest.mock.patch.object(hs.shutil, "which", return_value=None):
            c = hs.check_task_export(self._cfg(task_export="linear"))
        self.assertEqual(c["state"], "optional")
        self.assertIn("not on PATH", c["detail"])

    def test_python_check_passes_on_this_interpreter(self):
        self.assertEqual(hs.check_python()["state"], "ok")


class BrowserToolCheckTests(unittest.TestCase):
    def _cfg(self, value="auto"):
        cfg = {k: {"value": v[1], "source": "default"} for k, v in hs.SETTINGS.items()}
        cfg["browser_tool"] = {"value": value, "source": "test"}
        return cfg

    def test_auto_present_reports_the_binary_path(self):
        with unittest.mock.patch.object(hs.shutil, "which", return_value="/usr/local/bin/agent-browser"):
            c = hs.check_browser_tool(self._cfg("auto"))
        self.assertEqual(c["state"], "ok")
        self.assertIn("/usr/local/bin/agent-browser", c["detail"])

    def test_auto_missing_is_optional_with_npm_fix(self):
        with unittest.mock.patch.object(hs.shutil, "which", return_value=None):
            c = hs.check_browser_tool(self._cfg("auto"))
        self.assertEqual(c["state"], "optional")
        self.assertEqual(c["fix"], "npm i -g agent-browser")

    def test_configured_agent_browser_checks_the_binary(self):
        with unittest.mock.patch.object(hs.shutil, "which", return_value=None):
            c = hs.check_browser_tool(self._cfg("agent-browser"))
        self.assertEqual(c["state"], "optional")
        self.assertEqual(c["fix"], "npm i -g agent-browser")

    def test_other_configured_value_is_not_verifiable(self):
        with unittest.mock.patch.object(hs.shutil, "which", return_value="/should/not/matter"):
            c = hs.check_browser_tool(self._cfg("playwright-mcp"))
        self.assertEqual(c["state"], "ok")
        self.assertIn("playwright-mcp", c["detail"])
        self.assertIn("not verifiable from here", c["detail"])


class DoctorTests(unittest.TestCase):
    def test_individual_interface_skills_in_target_project(self):
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.dict(
                hs.os.environ, {"HOME": d}):
            root = pathlib.Path(d) / "app"
            skills = root / ".agents/skills"
            (skills / "interfaces").mkdir(parents=True)
            self.assertEqual(hs.check_companions(root)[0]["state"], "optional")
            for name in hs.INTERFACE_SKILLS:
                (skills / name).mkdir()
                (skills / name / "SKILL.md").touch()
                if name == "better-typography":
                    partial = hs.check_companions(root)[0]
                    self.assertEqual(partial["state"], "optional")
                    self.assertIn("found: better-typography", partial["detail"])
                    self.assertIn("better-colors", partial["detail"])
            full = hs.check_companions(root)[0]
            self.assertEqual(full["state"], "ok")
            self.assertIsNone(full["fix"])
            self.assertEqual(hs.check_companions(d)[0]["state"], "optional")

    def test_interfaces_plugin_manifest(self):
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.dict(
                hs.os.environ, {"HOME": d}):
            plugin = pathlib.Path(d) / ".claude/plugins/interfaces/.claude-plugin"
            plugin.mkdir(parents=True)
            (plugin / "plugin.json").write_text('{"name":"interfaces"}')
            self.assertEqual(hs.check_companions(d)[0]["state"], "ok")

    def test_doctor_is_read_only(self):
        """The doctor must not create the paths it reports as missing."""
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            with unittest.mock.patch.object(hs, "GLOBAL_CONFIG", root / "g.json"), \
                 unittest.mock.patch.dict(hs.os.environ,
                                          {"HUMANE_CORPUS_ROOT": str(root / "corpus"),
                                           "HUMANE_TOKEN_BASE": str(root / "b.tokens.json")}):
                hs.doctor(root)
            self.assertFalse((root / "corpus").exists())
            self.assertFalse((root / "b.tokens.json").exists())
            self.assertFalse((root / "g.json").exists())

    def test_doctor_reports_every_setting_and_check(self):
        report = hs.doctor(".")
        self.assertEqual(set(report["config"]), set(hs.SETTINGS))
        names = [c["name"] for c in report["checks"]]
        for expected in ("python3", "corpus", "token base", "image backend"):
            self.assertIn(expected, names)

    def test_render_states_nothing_was_changed(self):
        text = hs.render(hs.doctor("."))
        self.assertIn("Nothing was installed or changed", text)

    def test_optional_gaps_do_not_block(self):
        """Only a genuinely required check may report `missing`."""
        report = hs.doctor(".")
        for c in report["checks"]:
            if c["name"].startswith("companion") or c["name"] in (
                    "corpus", "token base", "project tokens", "image backend",
                    "task export", "browser tool"):
                self.assertNotEqual(c["state"], "missing", c["name"])


if __name__ == "__main__":
    unittest.main()


class CopyDriftTests(unittest.TestCase):
    """Drift between copies of a skill is a named outcome of this project, and
    the one failure the method cannot catch by reading a repo."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self.tmp.name)
        # a canonical checkout: <root>/humane/skills/<skill>
        self.canon = self.d / "repo" / "humane" / "skills"
        (self.canon / "jtbd" / "scripts").mkdir(parents=True)
        (self.canon / "jtbd" / "SKILL.md").write_text("---\nname: jtbd\n---\nbody\n")
        (self.canon / "jtbd" / "scripts" / "graph.py").write_text("# graph\n")
        manifest = self.canon.parent / ".claude-plugin"
        manifest.mkdir(parents=True)
        (manifest / "plugin.json").write_text(json.dumps({"version": "9.9.9"}))
        self.root = self.d / "elsewhere" / "skills"
        self.root.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def _check(self):
        return hs.check_humane_copies(roots=[self.root], canonical_root=self.canon,
                                      marketplaces=self.d / "no-marketplaces")

    def test_no_copies_is_clean(self):
        states = [c["state"] for c in self._check()]
        self.assertEqual(states, ["ok"])

    def test_symlink_back_to_the_checkout_is_the_good_case(self):
        (self.root / "jtbd").symlink_to(self.canon / "jtbd")
        checks = self._check()
        self.assertEqual(checks[0]["state"], "ok")
        self.assertIn("1 linked", checks[0]["detail"])

    def test_dangling_symlink_is_reported_not_treated_as_absent(self):
        """`exists()` follows the link, so a broken install read as "not
        installed" and the doctor reported no other copies — the loudest
        possible breakage, silently invisible."""
        (self.root / "jtbd").symlink_to(self.d / "gone" / "jtbd")
        checks = [c for c in self._check() if c["name"] == "humane copy"]
        self.assertEqual(len(checks), 1)
        self.assertIn("broken symlink", checks[0]["detail"])

    def test_copy_missing_a_file_is_named_precisely(self):
        """The real case: ~/.codex/skills/jtbd had lost scripts/graph.py, so
        Graph Mode silently did not exist on that agent."""
        dst = self.root / "jtbd"
        (dst / "scripts").mkdir(parents=True)
        (dst / "SKILL.md").write_text("---\nname: jtbd\n---\nbody\n")
        checks = [c for c in self._check() if c["name"] == "humane copy"]
        self.assertEqual(len(checks), 1)
        self.assertIn("scripts/graph.py", checks[0]["detail"])
        self.assertIn("missing 1 file", checks[0]["detail"])

    def test_symlink_to_a_different_repo_is_flagged(self):
        other = self.d / "other-repo" / "jtbd"
        other.mkdir(parents=True)
        (other / "SKILL.md").write_text("---\nname: jtbd\n---\ndifferent\n")
        (self.root / "jtbd").symlink_to(other)
        detail = [c for c in self._check() if c["name"] == "humane copy"][0]["detail"]
        self.assertIn("links to a different source", detail)
        self.assertIn("contents differ", detail)

    def test_identical_independent_copy_is_still_reported(self):
        """Identical today is not linked; it will drift the moment either moves."""
        dst = self.root / "jtbd"
        (dst / "scripts").mkdir(parents=True)
        (dst / "SKILL.md").write_text((self.canon / "jtbd" / "SKILL.md").read_text())
        (dst / "scripts" / "graph.py").write_text("# graph\n")
        detail = [c for c in self._check() if c["name"] == "humane copy"][0]["detail"]
        self.assertIn("identical for now", detail)

    def test_build_artefacts_do_not_count_as_drift(self):
        dst = self.root / "jtbd"
        (dst / "scripts" / "__pycache__").mkdir(parents=True)
        (dst / "scripts" / "__pycache__" / "x.pyc").write_text("junk")
        (dst / "SKILL.md").write_text((self.canon / "jtbd" / "SKILL.md").read_text())
        (dst / "scripts" / "graph.py").write_text("# graph\n")
        detail = [c for c in self._check() if c["name"] == "humane copy"][0]["detail"]
        self.assertNotIn("extra file", detail)

    def test_drift_never_blocks(self):
        dst = self.root / "jtbd"
        dst.mkdir(parents=True)
        (dst / "SKILL.md").write_text("different\n")
        for c in self._check():
            self.assertNotEqual(c["state"], "missing")


class MarketplaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self.tmp.name)
        self.canon = self.d / "repo" / "humane" / "skills"
        (self.canon / "jtbd").mkdir(parents=True)
        (self.canon / "jtbd" / "SKILL.md").write_text("x")
        (self.canon.parent / ".claude-plugin").mkdir(parents=True)
        (self.canon.parent / ".claude-plugin" / "plugin.json").write_text(
            json.dumps({"version": "0.9.0"}))
        self.base = self.d / "marketplaces"

    def tearDown(self):
        self.tmp.cleanup()

    def _install(self, version, skills):
        d = self.base / "humane-agentic-design" / "humane"
        (d / ".claude-plugin").mkdir(parents=True)
        (d / ".claude-plugin" / "plugin.json").write_text(json.dumps({"version": version}))
        for s in skills:
            (d / "skills" / s).mkdir(parents=True)
            (d / "skills" / s / "SKILL.md").write_text("x")

    def test_pinned_old_marketplace_is_flagged(self):
        """A registered marketplace pins a commit, so it reports itself in sync
        with its own remote while sitting versions behind the repo."""
        self._install("0.6.1", ["jtbd"])
        c = hs._check_plugin_marketplaces(self.base, self.canon)[0]
        self.assertEqual(c["state"], "optional")
        self.assertIn("v0.6.1", c["detail"])
        self.assertIn("v0.9.0", c["detail"])
        self.assertIn("/plugin update", c["fix"])

    def test_matching_marketplace_is_ok(self):
        self._install("0.9.0", ["jtbd"])
        self.assertEqual(hs._check_plugin_marketplaces(self.base, self.canon)[0]["state"], "ok")

    def test_absent_marketplace_dir_is_silent(self):
        self.assertEqual(hs._check_plugin_marketplaces(self.d / "nope", self.canon), [])


class SignatureTests(unittest.TestCase):
    """The signature must notice a changed script, not just changed prose."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self.tmp.name)
        self.canon = self.d / "repo" / "humane" / "skills"
        (self.canon / "jtbd" / "scripts").mkdir(parents=True)
        (self.canon / "jtbd" / "SKILL.md").write_text("prose\n")
        (self.canon / "jtbd" / "scripts" / "graph.py").write_text("# v2\n")
        (self.canon.parent / ".claude-plugin").mkdir(parents=True)
        (self.canon.parent / ".claude-plugin" / "plugin.json").write_text('{"version":"1"}')
        self.root = self.d / "elsewhere"
        (self.root / "jtbd" / "scripts").mkdir(parents=True)
        (self.root / "jtbd" / "SKILL.md").write_text("prose\n")          # identical prose
        (self.root / "jtbd" / "scripts" / "graph.py").write_text("# v1\n")  # older script

    def tearDown(self):
        self.tmp.cleanup()

    def test_same_prose_different_script_is_drift(self):
        checks = hs.check_humane_copies(roots=[self.root], canonical_root=self.canon,
                                        marketplaces=self.d / "none")
        detail = [c for c in checks if c["name"] == "humane copy"][0]["detail"]
        self.assertIn("same files, different contents", detail)

    def test_signature_ignores_build_artefacts(self):
        (self.root / "jtbd" / "__pycache__").mkdir()
        (self.root / "jtbd" / "__pycache__" / "x.pyc").write_bytes(b"junk")
        (self.root / "jtbd" / "scripts" / "graph.py").write_text("# v2\n")  # now identical
        checks = hs.check_humane_copies(roots=[self.root], canonical_root=self.canon,
                                        marketplaces=self.d / "none")
        detail = [c for c in checks if c["name"] == "humane copy"][0]["detail"]
        self.assertIn("identical for now", detail)
