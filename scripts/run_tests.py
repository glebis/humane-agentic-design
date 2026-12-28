#!/usr/bin/env python3
"""Run every test suite and validator in the repository. Needs pytest and pyyaml.

Usage: python3 scripts/run_tests.py [TEXT]   (TEXT limits it to matching paths)
Suites are discovered from tracked files, so a new one cannot be forgotten.
Each runs in its own process and directory, because skills install
independently and several have modules with the same name.
"""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
VALIDATORS = [
    ["humane/skills/semantic-micro-interactions/scripts/validate_map.py",
     "humane/skills/semantic-micro-interactions/templates/interaction-map.json"],
    ["humane/skills/narrative-scrollytelling/scripts/validate_map.py",
     "humane/skills/narrative-scrollytelling/templates/story-map.json"],
    ["humane/skills/design-frameworks/scripts/validate_fixtures.py"],
]


def suites():
    files = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard",
         "--", "tests", "evals", "humane", "humane-craft"],
        cwd=ROOT).decode().split("\0")
    return sorted({Path(f).parent for f in files
                   if Path(f).parent.name == "tests"
                   and Path(f).name.startswith("test_") and f.endswith(".py")})


def main():
    wanted = sys.argv[1] if len(sys.argv) > 1 else ""
    jobs = []
    for suite in suites():
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(("scripts", ".")))
        jobs.append((str(suite), [sys.executable, "-m", "pytest", "tests", "-q"],
                     ROOT / suite.parent, env))
    for args in VALIDATORS:
        jobs.append((args[0], [sys.executable, *args], ROOT, None))
    jobs = [job for job in jobs if wanted in job[0]]
    if not jobs:
        sys.exit(f"no suite matches {wanted!r}")
    failed = []
    for name, command, cwd, env in jobs:
        print(f"\n== {name}", flush=True)
        if subprocess.run(command, cwd=cwd, env=env).returncode:
            failed.append(name)
    print(f"\n{len(jobs) - len(failed)} of {len(jobs)} passed")
    if failed:
        sys.exit("failed: " + ", ".join(failed))


if __name__ == "__main__":
    main()
