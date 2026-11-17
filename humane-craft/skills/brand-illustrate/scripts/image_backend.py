"""Image-backend discovery shared by brand-illustrate, brandkit and design-tokens.

VENDORED: identical copies live in
  humane-craft/skills/brand-illustrate/scripts/image_backend.py
  humane-craft/skills/brandkit/scripts/image_backend.py
  humane/skills/design-tokens/scripts/dtokens/image_backend.py
Skills install independently, so none may import another's code. Edit one
copy, then copy it over the other two; tests/test_image_backend_vendored.py
fails the build while they differ.

The `image_backend` setting is owned by setup: project humane.json >
~/.humane/config.json > HUMANE_IMAGE_BACKEND > auto. Keep this order identical
to setup's table.
"""

import json
import os
import pathlib
import shutil


def _find_plugin_root():
    """The humane package root: the nearest parent holding .claude-plugin/."""
    here = pathlib.Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".claude-plugin").is_dir():
            return parent
    return here.parent

# Backend resolution. The generators live outside the plugin, so we discover
# them rather than depend on them — and the search must not assume any one
# agent's directory layout. Precedence, first hit wins:
#
#   1. HUMANE_IMAGE_BACKEND=<name>:<path>  — an explicit override, always wins
#   2. HUMANE_SKILLS_DIR                   — a colon-separated list of skill roots
#   3. the agent skill dirs we know about  — Claude Code, Codex, the `skills`
#      CLI convention, and this plugin's own tree
#   4. an executable of that name on PATH  — a generator packaged as a CLI
#
# Nothing here is Claude-specific: ~/.claude/skills is one candidate among
# several, not the assumption.
_PLUGIN_ROOT = _find_plugin_root()

# Where agents keep skills, relative to $HOME unless absolute.
_SKILL_ROOTS = [
    pathlib.Path("~/.claude/skills"),      # Claude Code
    pathlib.Path("~/.codex/skills"),       # Codex
    pathlib.Path("~/.config/skills"),      # XDG-ish
    pathlib.Path(".agents/skills"),        # `npx skills add`, project scope
    pathlib.Path(".claude/skills"),        # project scope
    _PLUGIN_ROOT / "skills",               # bundled alongside humane, if ever
]

# script filename within a skill dir, and the PATH executable name
_BACKENDS = {
    "gpt-image-2": {"script": "gpt_image_2.py", "exe": "gpt-image-2"},
    "gpt-image-2.5": {"script": "gpt_image_2.py", "exe": "gpt-image-2.5"},
    "nano-banana": {"script": "nano_banana.py", "exe": "nano-banana"},
}
_BACKEND_ALIASES = {"gpt-image-2.5": "gpt-image-2"}


def _config_value(project_dir=None):
    """The raw `image_backend` setting and where it came from, or (None, None).

    `setup` owns this setting: project `humane.json` > `~/.humane/config.json` >
    `HUMANE_IMAGE_BACKEND` > `auto`. It is re-read here rather than imported
    because skills install independently — brand-illustrate may sit on a machine
    without `setup`, and a hard import would break generation outright. Keep this
    order identical to setup's table.

    Reading only the environment (as this did) made the documented setting a
    no-op: `config --set image_backend=nano-banana` wrote a file nobody read,
    and the run silently went to whichever backend `auto` preferred.
    """
    def _get(path):
        try:
            data = json.loads(pathlib.Path(path).expanduser().read_text())
        except (OSError, ValueError):
            return None
        return data.get("image_backend") if isinstance(data, dict) else None

    for candidate in (pathlib.Path(project_dir or ".") / "humane.json",
                      pathlib.Path("~/.humane/config.json")):
        value = _get(candidate)
        if value:
            return str(value).strip(), str(candidate)
    raw = os.environ.get("HUMANE_IMAGE_BACKEND", "").strip()
    return (raw, "$HUMANE_IMAGE_BACKEND") if raw else (None, None)


def _env_override(project_dir=None):
    """The configured backend as (name, path). Accepts 'auto', 'name', or
    'name:/path/to/script'. 'auto' means "no explicit choice" — it resolves to
    (None, None) so the recipe's own preference still applies."""
    raw, _source = _config_value(project_dir)
    if not raw or raw == "auto":
        return None, None
    name, _, path = raw.partition(":")
    return _canonical_backend(name.strip()) or None, (path.strip() or None)


def _canonical_backend(name):
    return _BACKEND_ALIASES.get(name, name)


def _skill_roots():
    roots = []
    for entry in os.environ.get("HUMANE_SKILLS_DIR", "").split(os.pathsep):
        if entry.strip():
            roots.append(pathlib.Path(entry.strip()))
    roots.extend(_SKILL_ROOTS)
    return [r.expanduser() for r in roots]


def _is_runnable(path):
    """A backend must be a *file* we can actually execute.

    `.exists()` is true for a directory, so `HUMANE_IMAGE_BACKEND=name:/tmp` was
    reported as found and `override_valid`, and the run then tried to execute a
    directory. A `.py` script only needs to be readable (we put `python3` in
    front of it); anything else has to carry the executable bit.
    """
    p = pathlib.Path(path).expanduser()
    if not p.is_file():
        return False
    return p.suffix == ".py" or os.access(p, os.X_OK)


def probe_backends(project_dir=None):
    """Return {backend_name: script-path-or-executable}. See the precedence
    note at _SKILL_ROOTS; discovery never assumes a single agent's layout."""
    found = {}

    # 1. explicit override
    env_name, env_path = _env_override(project_dir)
    if env_name and env_path and _is_runnable(env_path):
        found[env_name] = str(pathlib.Path(env_path).expanduser())

    roots = _skill_roots()
    for name, spec in _BACKENDS.items():
        canonical = _canonical_backend(name)
        if canonical in found:
            continue
        # 2-3. a skill checkout under any known root
        for root in roots:
            cand = root / name / "scripts" / spec["script"]
            if cand.is_file():
                found[canonical] = str(cand)
                break
        else:
            # 4. a generator installed as a plain executable
            exe = shutil.which(spec["exe"])
            if exe:
                found[canonical] = exe
    return found


def backend_search_report(project_dir=None):
    """What was searched and what was found — for `backends` and for setup's
    doctor. Reporting the probed locations turns 'no backend' from a dead end
    into something the user can act on."""
    env_name, env_path = _env_override(project_dir)
    configured, source = _config_value(project_dir)
    return {
        "found": probe_backends(project_dir),
        "env": {"HUMANE_IMAGE_BACKEND": os.environ.get("HUMANE_IMAGE_BACKEND") or None,
                "HUMANE_SKILLS_DIR": os.environ.get("HUMANE_SKILLS_DIR") or None},
        # Which value won and which file supplied it — "why did it pick that?"
        # must be answerable without guessing at four layers.
        "configured": configured,
        "configured_source": source,
        "override_valid": bool(env_name and env_path and _is_runnable(env_path)),
        "roots_searched": [str(r) for r in _skill_roots()],
        "backends_known": sorted(_BACKENDS),
    }


def pick_backend(requested, found, project_dir=None):
    # An explicit configured backend outranks the recipe's stored choice: it is
    # the knob a user reaches for to redirect a run. `auto` is not a choice, so
    # it leaves the recipe's own preference intact.
    env_name, _ = _env_override(project_dir)
    if env_name:
        return env_name if env_name in found else None
    if requested and requested != "auto":
        requested = _canonical_backend(requested)
        return requested if requested in found else None
    # auto: prefer gpt-image-2 (has a seed flag for coherence), else nano-banana
    for pref in ("gpt-image-2", "gpt-image-2.5", "nano-banana"):
        if pref in found:
            return pref
    return None


canonical_backend = _canonical_backend
