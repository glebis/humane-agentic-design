"""Shipped files must not carry a real person's home directory.

Generated output committed as a template carries the machine it was made on.
Secret scanners do not flag that, because a path is not a credential.

This catches that sign only. It cannot recognise personal content without one.
"""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = re.compile(rb"(?:/Users|/home|[A-Za-z]:\\{1,2}Users\\{0,2})/?[A-Za-z0-9._-]+")


def test_pattern_recognises_home_directories():
    for sample in (rb"/Users/ada/jtbd", rb"/home/ada/x", rb"C:\Users\ada", rb"C:\\Users\\ada"):
        assert HOME.search(sample), sample
    assert not HOME.search(b"~/jtbd and /usr/local/bin")


def test_shipped_files_hold_no_home_directory_paths():
    names = subprocess.check_output(
        ["git", "ls-files", "-z", "humane", "humane-craft"], cwd=ROOT
    ).decode().split("\0")
    leaks = []
    for name in filter(None, names):
        path = ROOT / name
        if not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" in data:  # binary
            continue
        leaks += [f"{name}: {m.group().decode()}" for m in HOME.finditer(data)]
    assert not leaks, "personal paths in shipped files:\n" + "\n".join(leaks[:20])
