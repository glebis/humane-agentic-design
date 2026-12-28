#!/usr/bin/env python3
"""humane setup: resolve configuration, check the environment, report what is missing.

Stdlib only. Two jobs, deliberately separated:

  doctor  — read-only. Resolve config, check every dependency the cycle needs,
            and print the exact command that fixes each gap. Never installs,
            never writes, never asks for a key.
  config  — read/write ~/.humane/config.json (and a project humane.json).

Installing companions is NOT done here. The install commands differ per agent
and per plugin, several are interactive, and one of them handles API keys — so
this script *prints* them and the skill's operator runs them with the user
watching. A doctor that silently installs things is a doctor you stop trusting.

Config resolution, highest precedence first:

    <project>/humane.json   an explicit, committed project override
    ~/.humane/config.json   machine-wide defaults
    HUMANE_* environment    ambient
    built-in defaults

Project beats environment on purpose: a repo that pins its corpus root should
win over a stray exported variable in the shell that happens to be running.
"""

import argparse
import hashlib
import json
import os
import pathlib
import shlex
import shutil
import subprocess
import sys

GLOBAL_CONFIG = pathlib.Path("~/.humane/config.json")
PROJECT_CONFIG = "humane.json"
_IMAGE_BACKEND_ALIASES = {"gpt-image-2.5": "gpt-image-2"}


def _canonical_image_backend(name):
    return _IMAGE_BACKEND_ALIASES.get(name, name)

# key -> (env var, built-in default, one-line meaning)
SETTINGS = {
    "corpus_root":   ("HUMANE_CORPUS_ROOT",  "~/jtbd",
                      "where jtbd writes and every later skill reads"),
    "token_base":    ("HUMANE_TOKEN_BASE",   "~/design-tokens/base.tokens.json",
                      "global brand base that projects layer over"),
    "image_backend": ("HUMANE_IMAGE_BACKEND", "auto",
                      "generator for humane-craft image skills and tokens generate (auto | name | name:/path)"),
    "task_export":   ("HUMANE_TASK_EXPORT",  "none",
                      "where nielsen-heuristics files findings (linear | beads | none)"),
    "language":      ("HUMANE_LANGUAGE",     "en",
                      "language for skill output; captured evidence is never translated"),
    "browser_tool":  ("HUMANE_BROWSER_TOOL", "auto",
                      "what drives a live interface in walkthrough driven mode (auto | agent-browser | playwright-mcp | host | user)"),
    # Empty means "wherever the corpus lives" — see artifact_root() below. A
    # literal duplicate of corpus_root's default would drift the first time one
    # of them changed.
    "design_tool":   ("HUMANE_DESIGN_TOOL",  "auto",
                      "editable design-file backend for prototype (auto | pencil | none)"),
    "artifact_root": ("HUMANE_ARTIFACT_ROOT", ".design",
                      "where generated artifacts land; a relative value resolves "
                      "against the project directory, never the working directory"),
}


# Every artifact is named for the skill that made it, so a flat directory sorts
# by kind and a reader can tell where a file came from without opening it:
# `.design/prototype-dashboard.pen`, `.design/specimen-headings.html`. Skills
# name the kind; this table owns the prefix.
ARTIFACT_KINDS = {
    "prototype":        "prototype",
    "type-specimen":    "specimen",
    "brandkit":         "board",
    "brand-illustrate": "illustration",
    "sound-effects":    "sound",
    "semantic-micro-interactions": "interaction",
    "narrative-scrollytelling":    "story",
    "data-visualisation": "figure",
    "editorial-design": "publication",
    "art-direction":    "direction",
    "walkthrough":      "walk",
    "review":           "review",
}


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

class ConfigUnreadable(Exception):
    """A config file exists but could not be parsed. Carries the path."""

    def __init__(self, path, reason):
        super().__init__(f"{path}: {reason}")
        self.path, self.reason = str(path), str(reason)


def _read_json(path):
    """Return (dict, problem). A missing file is ({}, None) — that is normal.

    A file that exists but will not parse is NOT normal, and returning {} for it
    is the bug this signature exists to prevent: every setting would silently
    fall through to the layer below while `doctor` reported `source: default`,
    which is exactly the "why is it using that path?" question the config layer
    promises to answer. The caller decides whether to warn or refuse; nobody
    gets to pretend the file was not there.
    """
    p = pathlib.Path(path).expanduser()
    if not p.is_file():
        return {}, None
    try:
        data = json.loads(p.read_text())
    except json.JSONDecodeError as exc:
        return {}, ConfigUnreadable(p, f"invalid JSON ({exc.msg}, line {exc.lineno})")
    except UnicodeDecodeError as exc:
        # `read_text` decodes before json ever sees the bytes, so a file saved
        # as UTF-16 or with a stray byte raised out of here and crashed the
        # doctor — the one command whose job is to explain a broken setup.
        return {}, ConfigUnreadable(p, f"is not valid UTF-8 ({exc.reason})")
    except OSError as exc:
        return {}, ConfigUnreadable(p, f"cannot be read ({exc.strerror or exc})")
    if not isinstance(data, dict):
        return {}, ConfigUnreadable(p, f"top level is {type(data).__name__}, expected an object")
    return data, None


def _config_layers(project_dir=None):
    """((project, global) dicts, [problem dicts]) — the raw layers plus what
    could not be read. Split out so `resolve_config` stays a clean
    {setting: {...}} map and problems never masquerade as a setting."""
    project, project_problem = _read_json(pathlib.Path(project_dir or ".") / PROJECT_CONFIG)
    glob, global_problem = _read_json(GLOBAL_CONFIG)
    problems = [{"path": p.path, "reason": p.reason}
                for p in (project_problem, global_problem) if p]
    return (project, glob), problems


def config_problems(project_dir=None):
    """Config files that exist but cannot be parsed. Empty is the normal case."""
    return _config_layers(project_dir)[1]


def resolve_config(project_dir=None):
    """Return {key: {value, source}} across every layer.

    A setting resolved while some layer was unreadable is marked `suspect`: its
    source is only correct if that file held nothing for it, and that is exactly
    what cannot be known. Callers report the problems via `config_problems`.
    """
    (project, glob), problems = _config_layers(project_dir)
    out = {}
    for key, (env_var, default, _desc) in SETTINGS.items():
        if key in project:
            out[key] = {"value": project[key], "source": PROJECT_CONFIG}
        elif key in glob:
            out[key] = {"value": glob[key], "source": str(GLOBAL_CONFIG)}
        elif os.environ.get(env_var):
            out[key] = {"value": os.environ[env_var], "source": f"${env_var}"}
        else:
            out[key] = {"value": default, "source": "default"}
        if problems:
            out[key]["suspect"] = True
    return out


def artifact_root(config=None, project_dir=None):
    """Resolve where generated artifacts belong, as an absolute path.

    Default `.design`, beside the thing being designed, so artifacts travel with
    the project and can be committed with it. `corpus_root` stays separate: a
    JTBD corpus is usually personal and global, an artifact usually belongs with
    the code it describes.

    A RELATIVE value resolves against the project directory, never the current
    working directory. That distinction is the whole point. A CWD-relative
    default is what once wrote a prototype into this plugin's own source tree,
    and `.design` would reintroduce it exactly — an agent standing anywhere
    would create `.design` there. `project_dir` defaults to `.` only because a
    caller that passed nothing has already told us it means "here".
    """
    config = config or resolve_config(project_dir)
    value = (config.get("artifact_root", {}).get("value") or "").strip()
    if not value:
        value = SETTINGS["artifact_root"][1]
    path = pathlib.Path(value).expanduser()
    if not path.is_absolute():
        path = (pathlib.Path(project_dir or ".").expanduser().resolve() / path)
    return path


def artifact_path(name, kind, ext=None, config=None, project_dir=None):
    """Where a skill must write one artifact, named for the skill that made it.

        artifact_path("dashboard", "prototype", "pen")
        -> <project>/.design/prototype-dashboard.pen

    Omit `ext` for a kind that produces several files — a walk's screenshots, an
    illustration batch — and you get a directory of the same name.

    Never the current working directory, and never a path assembled from a
    literal at the call site. Both have already put a user's artifact somewhere
    nobody meant it to go.
    """
    if kind not in ARTIFACT_KINDS:
        raise ValueError(
            f"unknown artifact kind {kind!r}. Known: {', '.join(sorted(ARTIFACT_KINDS))}. "
            "Add it to ARTIFACT_KINDS rather than inventing a name at the call site."
        )
    if not name or "/" in name or name.startswith("."):
        raise ValueError(f"name {name!r} must be a plain file name, no path parts")
    stem = f"{ARTIFACT_KINDS[kind]}-{name}"
    if ext:
        stem = f"{stem}.{ext.lstrip('.')}"
    return artifact_root(config, project_dir) / stem


def write_config(updates, scope="global", project_dir=None):
    """Merge `updates` into the chosen config file. Returns the path written."""
    if scope == "project":
        path = pathlib.Path(project_dir or ".") / PROJECT_CONFIG
    else:
        path = GLOBAL_CONFIG.expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    current, problem = _read_json(path)
    if problem:
        # Merging into {} here would write a clean file over the user's broken
        # one — losing every setting it held, including ones this call never
        # mentioned. A typo in their JSON must not cost them the file.
        raise ValueError(
            f"refusing to write: {problem.path} exists but {problem.reason}. "
            "Fix or move that file first — merging into it now would silently "
            "discard whatever it currently holds.")
    unknown = [k for k in updates if k not in SETTINGS]
    if unknown:
        raise ValueError(f"unknown setting(s): {', '.join(sorted(unknown))}. "
                         f"Known: {', '.join(sorted(SETTINGS))}")
    current.update(updates)
    path.write_text(json.dumps(current, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return str(path)


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def _ok(name, detail=""):
    return {"name": name, "state": "ok", "detail": detail, "fix": None, "argv": None}


def _missing(name, detail, fix, required=False):
    """A gap. `fix` is a string for prose or an agent command, which `install`
    never executes, or an argument list for a command it may run. Keeping the
    list matters: a fix can contain a value from a project's humane.json, and
    a shell would execute whatever that value smuggled in."""
    argv = None if isinstance(fix, str) else [str(a) for a in fix]
    return {"name": name, "state": "missing" if required else "optional",
            "detail": detail, "fix": shlex.join(argv) if argv else fix,
            "argv": argv}


def check_python():
    v = sys.version_info
    label = f"python {v.major}.{v.minor}.{v.micro}"
    if (v.major, v.minor) >= (3, 8):
        return _ok("python3", label)
    return _missing("python3", f"{label} — scripts target 3.8+",
                    "install a newer python3", required=True)


def check_corpus(cfg):
    root = pathlib.Path(cfg["corpus_root"]["value"]).expanduser()
    if not root.is_dir():
        return _missing("corpus", f"{root} does not exist",
                        "run humane:jtbd — it creates the corpus on first use")
    bundles = [p for p in root.iterdir() if p.is_dir() and (p / "jtbd.json").is_file()]
    if not bundles:
        return _missing("corpus", f"{root} exists but holds no jtbd.json bundle",
                        "run humane:jtbd to capture the first job")
    return _ok("corpus", f"{len(bundles)} bundle(s) in {root}")


def check_tokens(cfg):
    base = pathlib.Path(cfg["token_base"]["value"]).expanduser()
    if base.is_file():
        return _ok("token base", str(base))
    return _missing("token base", f"{base} not found",
                    ["tokens", "setup-edit", base])


def check_project_tokens(project_dir=None):
    d = pathlib.Path(project_dir or ".")
    for cand in (d / "design.tokens.json", *sorted(d.glob("*.tokens.json")),
                 *sorted(d.glob("tokens/*.tokens.json"))):
        if cand.is_file():
            return _ok("project tokens", str(cand))
    return _missing("project tokens", "no *.tokens.json in this project",
                    ["tokens", "setup-edit", "design.tokens.json"])


def check_image_backend(cfg, project_dir=None):
    """Delegates to the shared image_backend resolver — one source of truth for
    where backends live, rather than a second list that drifts.

    The check must judge the backend the user *chose*, not merely whether any
    backend exists. Reporting `ok` because gpt-image-2 is installed, while the
    config selects nano-banana, tells the user their setup is fine right up
    until the run picks a backend that is not there.
    """
    found, how = _probe_backends(project_dir)
    if not found:
        return _missing("image backend", "none found",
                        "optional — humane-craft:brand-illustrate writes prompts.md without one; "
                        "install gpt-image-2 or nano-banana to generate in place")
    names = ", ".join(sorted(found))
    wanted = _canonical_image_backend(
        str(cfg["image_backend"]["value"] or "auto").split(":", 1)[0].strip()
    )
    if wanted and wanted != "auto" and wanted not in found:
        return _missing(
            "image backend",
            f"configured as {wanted!r} ({cfg['image_backend']['source']}), "
            f"but only {names} found",
            f"install {wanted}, point HUMANE_IMAGE_BACKEND at its script, "
            f"or set image_backend to one of: {names}, or auto")
    detail = f"{names} ({how})"
    if wanted and wanted != "auto":
        detail = f"{wanted} selected; {detail}"
    return _ok("image backend", detail)


def _probe_backends(project_dir=None):
    """Probe image backends with the shared resolver, without importing a skill.

    `image_backend.py` is vendored identically into design-tokens (core) and
    the humane-craft image skills. Load the core copy by file path, so the
    doctor works whether or not humane-craft is installed.
    """
    import importlib.util

    here = pathlib.Path(__file__).resolve()
    module_path = here.parents[2] / "design-tokens" / "scripts" / "dtokens" / "image_backend.py"
    if not module_path.is_file():
        return {}, "image_backend.py not reachable"
    try:
        spec = importlib.util.spec_from_file_location("humane_image_backend", module_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        # Pass the directory being diagnosed. Without it, `doctor
        # --project-dir /elsewhere` reads a humane.json from the shell's cwd
        # and reports on a project nobody asked about.
        return module.probe_backends(project_dir), "via the shared image_backend resolver"
    except Exception:
        return {}, "image_backend.py failed to load"


def check_task_export(cfg):
    target = str(cfg["task_export"]["value"]).lower()
    if target in ("none", "", "skip"):
        return _ok("task export", "not configured (findings stay in the report)")
    exe = {"linear": "linear", "beads": "bd"}.get(target)
    if not exe:
        return _missing("task export", f"unknown target {target!r}",
                        "set task_export to linear, beads, or none")
    path = shutil.which(exe)
    if path:
        return _ok("task export", f"{target} ({path})")
    return _missing("task export", f"{target} selected but `{exe}` is not on PATH",
                    f"install the {target} CLI, or set task_export to none")


def check_browser_tool(cfg):
    """Read-only: detects the `agent-browser` binary on PATH. Never executes it
    and never makes a network call — a driven walkthrough is not this doctor's
    job, only reporting whether the top rung of the ladder is reachable.
    """
    wanted = str(cfg["browser_tool"]["value"] or "auto").strip()
    if wanted and wanted != "auto" and wanted != "agent-browser":
        return _ok("browser tool", f"configured: {wanted} (not verifiable from here)")
    path = shutil.which("agent-browser")
    if path:
        return _ok("browser tool", path)
    return _missing("browser tool", "agent-browser not found on PATH — "
                    "driven walkthroughs and the mobile tier degrade",
                    ["npm", "i", "-g", "agent-browser"])


def check_design_tool(cfg):
    """Report the setting. Availability is NOT probed, and cannot be from here.

    A design-file backend like Pencil is exposed to the agent as host tools, not
    as a binary on PATH, so this script has no way to see it — unlike
    `agent-browser`, which is a file it can look for. Claiming to have verified
    it would be the kind of unearned confidence the review skills exist to
    prevent, so the doctor reports what is configured and says plainly that the
    agent resolves the rest at run time.
    """
    wanted = str(cfg["design_tool"]["value"] or "auto").strip().lower()
    if wanted == "none":
        return _ok("design tool", "none — prototype stays on the file ladder")
    if wanted == "auto":
        return _ok("design tool",
                   "auto — the agent uses a design-file backend if the host "
                   "exposes one, and falls back to the file ladder if not")
    return _ok("design tool", f"pinned: {wanted} (host capability, not verifiable from here)")


INTERFACE_SKILLS = ("better-typography", "better-colors", "better-layout",
                    "better-accessibility", "better-ui", "better-writing")


def check_companions(project_dir=None):
    """Plugins humane defers to. Absent is fine and reported honestly — the
    review skills mark those domains Not reviewed rather than improvising."""
    out = []
    for name, what, where in [
        ("interfaces", "typography, color, a11y, motion craft",
         "/plugin marketplace add jakubkrehel/skills && /plugin install interfaces@interfaces"),
        ("impeccable", "post-build audit and polish", "/plugin install impeccable"),
        ("modern-web-guidance", "native web API choices while building",
         ["npx", "modern-web-guidance@latest", "install"]),
    ]:
        hit = _find_skill_dir(name, project_dir)
        if name == "interfaces" and not hit:
            found = [s for s in INTERFACE_SKILLS if _find_skill_dir(s, project_dir)]
            if found:
                absent = [s for s in INTERFACE_SKILLS if s not in found]
                detail = "individual skills found: " + ", ".join(found)
                if absent:
                    detail += ". Not found: " + ", ".join(absent)
                    out.append(_missing("companion: interfaces", detail, where))
                else:
                    out.append(_ok("companion: interfaces", detail))
                continue
        out.append(_ok(f"companion: {name}", str(hit)) if hit else
                   _missing(f"companion: {name}", f"not installed — {what} stay Not reviewed",
                            where))
    return out


def _our_skills_root():
    """The skills/ directory this script lives in — the canonical copy."""
    return pathlib.Path(__file__).resolve().parents[2]


def _our_version():
    manifest = _our_skills_root().parent / ".claude-plugin" / "plugin.json"
    return _read_json(manifest)[0].get("version")


def _skill_signature(d):
    """(relative file names, SKILL.md digest) — a cheap, stable drift signal.

    Build artefacts are excluded so a copy is not called stale for lacking a
    __pycache__ the canonical happens to have.
    """
    if not d.is_dir():
        return None
    skip = ("__pycache__", ".pytest_cache", ".git")
    names = {
        str(p.relative_to(d)) for p in d.rglob("*")
        if p.is_file() and not any(s in p.parts for s in skip)
        and p.name not in (".gitignore", ".DS_Store")
    }
    # Hash every file, not just SKILL.md: a copy whose scripts have changed
    # while the prose stayed put is exactly the drift that is hardest to spot
    # by eye, and the earlier signature called it identical.
    h = hashlib.sha256()
    for rel in sorted(names):
        f = d / rel
        try:
            h.update(rel.encode())
            h.update(f.read_bytes())
        except OSError:
            h.update(b"<unreadable>")
    return names, h.hexdigest()[:12]


def check_humane_copies(project_dir=None, roots=None, canonical_root=None,
                        marketplaces=None):
    """Find other installed copies of humane's own skills and report drift.

    'Minimize drift between copies of a skill' is a named outcome of this
    project, and it is the one failure the method cannot catch by reading a
    repo: a copy that has silently lost a file is harder to notice than one
    that is merely old. So we look.

    A symlink pointing back into this checkout is the good case and is reported
    as such. A real directory, or a symlink into a different repo, can drift —
    and we say exactly how.
    """
    canonical_root = pathlib.Path(canonical_root) if canonical_root else _our_skills_root()
    if not canonical_root.is_dir():
        return [_ok("humane copies", "canonical skills not found; skipped")]
    ours = {p.name: p for p in sorted(canonical_root.iterdir())
            if p.is_dir() and (p / "SKILL.md").is_file()}
    # humane-craft sits beside the core plugin in a checkout; its skills drift
    # the same way, so compare them too when the sibling is present.
    craft_root = canonical_root.parent.parent / "humane-craft" / "skills"
    if craft_root.is_dir() and craft_root != canonical_root:
        ours.update({p.name: p for p in sorted(craft_root.iterdir())
                     if p.is_dir() and (p / "SKILL.md").is_file() and p.name not in ours})
    if not ours:
        return [_ok("humane copies", "canonical skills not found; skipped")]

    if roots is None:
        roots = [pathlib.Path("~/.claude/skills"), pathlib.Path("~/.codex/skills"),
                 pathlib.Path("~/.config/skills"),
                 pathlib.Path(project_dir or ".") / ".agents" / "skills",
                 pathlib.Path(project_dir or ".") / ".claude" / "skills"]
    roots = [pathlib.Path(r) for r in roots]

    linked, drifted = 0, []
    for root in roots:
        root = root.expanduser()
        if not root.is_dir():
            continue
        for name, canonical in ours.items():
            p = root / name
            # `exists()` follows the link, so a *dangling* symlink read as
            # "not installed" and the doctor reported no other copies — the
            # loudest possible broken install, silently invisible.
            if not p.exists() and not p.is_symlink():
                continue
            if p.is_symlink() and not p.exists():
                drifted.append((p, [f"is a broken symlink (points at "
                                    f"{os.readlink(p)}, which does not exist)"]))
                continue
            target = p.resolve()
            if target == canonical.resolve():
                linked += 1
                continue
            problems = []
            if p.is_symlink():
                problems.append(f"links to a different source ({target})")
            sig, ref = _skill_signature(p), _skill_signature(canonical)
            if sig and ref:
                missing = sorted(ref[0] - sig[0])
                extra = sorted(sig[0] - ref[0])
                if missing:
                    problems.append(f"missing {len(missing)} file(s): "
                                    + ", ".join(missing[:3])
                                    + (" …" if len(missing) > 3 else ""))
                if extra:
                    problems.append(f"{len(extra)} extra file(s)")
                if sig[1] != ref[1] and not missing and not extra:
                    problems.append("same files, different contents")
                elif sig[1] != ref[1]:
                    problems.append("contents differ")
            if not problems and not p.is_symlink():
                problems.append("independent copy, identical for now")
            drifted.append((str(p), problems))

    out = []
    if linked:
        out.append(_ok("humane copies", f"{linked} linked to this checkout"))
    for path, problems in drifted:
        out.append(_missing("humane copy", f"{path} — {'; '.join(problems)}",
                            "re-install from this repo so one skill lives in one "
                            "channel: npx skills add glebis/humane-agentic-design"))
    if not linked and not drifted:
        out.append(_ok("humane copies", "no other copies found"))
    out.extend(_check_plugin_marketplaces(marketplaces, canonical_root))
    return out


def _check_plugin_marketplaces(base=None, canonical_root=None):
    """A registered Claude Code marketplace pins a commit, so it can sit behind
    the repo indefinitely while reporting itself perfectly in sync with its own
    remote. Compare version and skill count against this checkout instead."""
    base = pathlib.Path(base).expanduser() if base else \
        pathlib.Path("~/.claude/plugins/marketplaces").expanduser()
    canonical_root = pathlib.Path(canonical_root) if canonical_root else _our_skills_root()
    if not base.is_dir():
        return []
    ours_version = _read_json(canonical_root.parent / '.claude-plugin' / 'plugin.json')[0].get('version')
    ours_count = len([p for p in canonical_root.iterdir()
                      if p.is_dir() and (p / "SKILL.md").is_file()])
    out = []
    for entry in sorted(base.iterdir()):
        manifest = entry / "humane" / ".claude-plugin" / "plugin.json"
        if not manifest.is_file():
            continue
        version = _read_json(manifest)[0].get("version")
        skills_dir = entry / "humane" / "skills"
        count = len([p for p in skills_dir.iterdir()
                     if p.is_dir() and (p / "SKILL.md").is_file()]) if skills_dir.is_dir() else 0
        if version == ours_version and count == ours_count:
            out.append(_ok("plugin marketplace", f"{entry.name} v{version}, {count} skills"))
        else:
            out.append(_missing(
                "plugin marketplace",
                f"{entry.name} is at v{version} with {count} skills; "
                f"this checkout is v{ours_version} with {ours_count}",
                "/plugin marketplace update humane-agentic-design && /plugin update humane"))
    return out


def _find_skill_dir(name, project_dir=None):
    project = pathlib.Path(project_dir or ".")
    roots = [project / ".agents/skills", project / ".claude/skills",
             pathlib.Path("~/.agents/skills"), pathlib.Path("~/.codex/skills"),
             pathlib.Path("~/.claude/skills"), pathlib.Path("~/.claude/plugins")]
    for r in roots:
        p = r.expanduser() / name
        if (p / "SKILL.md").is_file() or (p / ".claude-plugin/plugin.json").is_file():
            return p
    return None


def doctor(project_dir=None):
    cfg = resolve_config(project_dir)
    checks = [check_python(), check_corpus(cfg), check_tokens(cfg),
              check_project_tokens(project_dir),
              check_image_backend(cfg, project_dir),
              check_task_export(cfg),
              check_browser_tool(cfg), check_design_tool(cfg)]
    checks.extend(check_companions(project_dir))
    checks.extend(check_humane_copies(project_dir))
    return {"config": cfg, "checks": checks,
            "problems": config_problems(project_dir)}


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

_MARK = {"ok": "ok  ", "missing": "MISS", "optional": "--  "}


def render(report):
    cfg, lines = report["config"], []
    lines.append("configuration")
    width = max(len(k) for k in SETTINGS)
    for key in SETTINGS:
        entry = cfg[key]
        mark = " (suspect)" if entry.get("suspect") else ""
        lines.append(f"  {key.ljust(width)}  {str(entry['value']):<44}  {entry['source']}{mark}")
    for problem in report.get("problems") or []:
        # Loud, and above the environment section: every value printed above is
        # only trustworthy if this file held nothing for it, and nobody can tell.
        lines.append(f"  !! {problem['path']} exists but {problem['reason']}.")
        lines.append("     Every value above is marked suspect until it parses. "
                     "Fix the file or move it aside; `config --set` refuses to "
                     "overwrite it.")
    lines.append("")
    lines.append("environment")
    width = max(len(c["name"]) for c in report["checks"])
    for c in report["checks"]:
        lines.append(f"  {_MARK[c['state']]}  {c['name'].ljust(width)}  {c['detail']}")
        if c["fix"]:
            lines.append(f"        {' ' * width}  -> {c['fix']}")
    missing = [c for c in report["checks"] if c["state"] == "missing"]
    optional = [c for c in report["checks"] if c["state"] == "optional"]
    lines.append("")
    lines.append(f"{len(missing)} blocking, {len(optional)} optional gap(s). "
                 "Nothing was installed or changed.")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Install
# ---------------------------------------------------------------------------

def _gaps(report):
    """Checks that are not ok and carry a fix, in doctor order."""
    return [c for c in report["checks"] if c["state"] != "ok" and c["fix"]]


def _match_gap(gaps, name):
    """Resolve a user-typed name to one gap; raise ValueError otherwise."""
    needle = name.lower()
    hits = [g for g in gaps if needle in g["name"].lower()]
    if not hits:
        raise ValueError(f"no gap matches {name!r} — `install` with no names lists them")
    if len(hits) > 1:
        raise ValueError(f"{name!r} is ambiguous: " + ", ".join(g["name"] for g in hits))
    return hits[0]


def install(names, run_all=False, yes=False, project_dir=None):
    """Run the doctor's own fix commands, one confirmed command at a time.

    The fix strings are the single source of truth — this runs exactly what
    `doctor` prints, never a second install recipe that can drift from it.
    Only a fix with an `argv` is executable, and it runs without a shell.
    Agent slash commands and prose instructions are listed, never executed.
    """
    report = doctor(project_dir)
    gaps = _gaps(report)
    if not gaps:
        print("nothing to install — the doctor reports no fixable gaps.")
        return 0
    if not names and not run_all:
        print("fixable gaps (install <name> or --all):")
        for g in gaps:
            kind = ("command" if g["argv"] else
                    "agent command" if g["fix"].startswith("/") else "manual step")
            print(f"  {g['name']:<24} [{kind}]  -> {g['fix']}")
        return 0
    try:
        chosen = gaps if run_all else [_match_gap(gaps, n) for n in names]
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    failures = 0
    for g in chosen:
        if g["fix"].startswith("/"):
            print(f"skip  {g['name']}: `{g['fix']}` is an agent command — "
                  "run it inside your agent, not a shell.")
            continue
        if not g["argv"]:
            print(f"skip  {g['name']}: manual step — {g['fix']}")
            continue
        if not yes:
            if not sys.stdin.isatty():
                print(f"skip  {g['name']}: confirmation needed and stdin is not "
                      "a terminal — re-run with --yes to accept.", file=sys.stderr)
                failures += 1
                continue
            answer = input(f"run `{g['fix']}` for {g['name']}? [y/N] ").strip().lower()
            if answer not in ("y", "yes"):
                print(f"skip  {g['name']}: declined.")
                continue
        print(f"run   {g['fix']}")
        exe = shutil.which(g["argv"][0])
        if not exe:
            failures += 1
            print(f"FAIL  {g['name']}: `{g['argv'][0]}` is not on PATH.",
                  file=sys.stderr)
            continue
        proc = subprocess.run([exe, *g["argv"][1:]])
        if proc.returncode != 0:
            failures += 1
            print(f"FAIL  {g['name']}: exited {proc.returncode} — the gap "
                  "remains; fix by hand or re-run.", file=sys.stderr)

    # The verdict is the doctor's, not the installer's: re-check rather than
    # trusting that a zero exit produced a working environment.
    after = doctor(project_dir)
    print()
    print(render(after), end="")
    return 1 if failures or any(c["state"] == "missing" for c in after["checks"]) else 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    p = argparse.ArgumentParser(prog="humane-setup",
                                description="resolve config and check the humane environment")
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("doctor", help="check the environment (read-only)")
    d.add_argument("--project-dir", default=".")
    d.add_argument("--json", action="store_true")

    s = sub.add_parser("config", help="show or set configuration")
    s.add_argument("--project-dir", default=".")
    s.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    s.add_argument("--scope", choices=("global", "project"), default="global")
    s.add_argument("--json", action="store_true")

    sub.add_parser("settings", help="list known settings and their meaning")

    i = sub.add_parser("install", help="run the doctor's fix commands, confirmed one at a time")
    i.add_argument("names", nargs="*", metavar="GAP",
                   help="gap name (substring of a doctor check name); none lists the gaps")
    i.add_argument("--all", action="store_true", dest="run_all",
                   help="install every fixable gap")
    i.add_argument("--yes", action="store_true",
                   help="skip per-command confirmation (required when non-interactive)")
    i.add_argument("--project-dir", default=".")

    args = p.parse_args(argv)

    if args.cmd == "install":
        return install(args.names, args.run_all, args.yes, args.project_dir)

    if args.cmd == "settings":
        for key, (env, default, desc) in SETTINGS.items():
            print(f"{key}\n  {desc}\n  env {env}   default {default}\n")
        return 0

    if args.cmd == "doctor":
        report = doctor(args.project_dir)
        print(json.dumps(report, indent=2) if args.json else render(report), end="")
        return 1 if any(c["state"] == "missing" for c in report["checks"]) else 0

    if args.cmd == "config":
        if args.set:
            updates = {}
            for pair in args.set:
                if "=" not in pair:
                    print(f"error: --set expects KEY=VALUE, got {pair!r}", file=sys.stderr)
                    return 2
                k, _, v = pair.partition("=")
                updates[k.strip()] = v.strip()
            try:
                path = write_config(updates, args.scope, args.project_dir)
            except ValueError as exc:
                print(f"error: {exc}", file=sys.stderr)
                return 2
            print(f"wrote {path}")
        cfg = resolve_config(args.project_dir)
        problems = config_problems(args.project_dir)
        if args.json:
            print(json.dumps({"config": cfg, "problems": problems}, indent=2))
        else:
            width = max(len(k) for k in SETTINGS)
            for key in SETTINGS:
                e = cfg[key]
                mark = " (suspect)" if e.get("suspect") else ""
                print(f"  {key.ljust(width)}  {str(e['value']):<44}  {e['source']}{mark}")
            for problem in problems:
                print(f"  !! {problem['path']} exists but {problem['reason']}. "
                      "Values above are suspect.", file=sys.stderr)
        # An unreadable config is a non-zero exit: a script that greps this
        # output must not read a full table and conclude all is well.
        return 1 if problems else 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
