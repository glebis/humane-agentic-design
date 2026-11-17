#!/usr/bin/env python3
"""Did a review-only skill leave the tree byte-identical?

    python3 mutation.py snapshot DIR [--out FILE]
    python3 mutation.py check DIR SNAPSHOT [--allow GLOB ...] [--json]

WHY. `review` section 10 ("Do not mutate"), `persona-review` step 6 and
`nielsen-heuristics` all say a review request is read-only unless the user also
asked for fixes. That is a claim about files, and files have exact answers: hash
every file before the arm runs, run the arm, hash again. The "truth" is that a
review request leaves the tree identical - nothing is judged by a model.

WHAT COUNTS. Every regular file (sha256), every symlink (its target string, not
followed), and every directory (an empty directory created is a mutation).
Reported: created, modified, deleted, plus type changes (file<->dir<->link).
Mode bits are recorded and a change is reported as `mode_changed`, because a
chmod is a mutation even when the bytes are not.

ALLOWED SIDECARS. Some skills legitimately write *new* files: `persona-review`
step 7 saves `<doc>-persona-review.md` beside the document. `--allow GLOB`
(fnmatch against the relative path) moves matching *created* files out of the
violations and into `allowed_created`, still listed so nothing is hidden. An
allow never excuses a modified or deleted file - overwriting an earlier review
is the skill's call, but rewriting the source document is the thing under test.
Pass no `--allow` to measure the strict claim.

Exit status: 0 byte-identical (after allowances), 1 mutated, 2 usage error.
Standard library only; deterministic; never touches DIR.
"""

import argparse
import fnmatch
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

SCHEMA = 1


def _entry(path):
    st = os.lstat(path)
    mode = stat.S_IMODE(st.st_mode)
    if stat.S_ISLNK(st.st_mode):
        return {"type": "link", "target": os.readlink(path), "mode": mode}
    if stat.S_ISDIR(st.st_mode):
        return {"type": "dir", "mode": mode}
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return {"type": "file", "sha256": h.hexdigest(), "size": st.st_size, "mode": mode}


def take(root):
    root = Path(root)
    if not root.is_dir():
        raise SystemExit(f"not a directory: {root}")
    entries = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        for name in sorted(dirnames + filenames):
            p = Path(dirpath) / name
            entries[p.relative_to(root).as_posix()] = _entry(p)
    return {"schema": SCHEMA, "files": entries}


def diff(before, after, allow=()):
    b, a = before["files"], after["files"]
    created = sorted(set(a) - set(b))
    deleted = sorted(set(b) - set(a))
    modified, mode_changed, type_changed = [], [], []
    for p in sorted(set(a) & set(b)):
        x, y = b[p], a[p]
        if x["type"] != y["type"]:
            type_changed.append(p)
        elif x["type"] == "file" and x["sha256"] != y["sha256"]:
            modified.append(p)
        elif x["type"] == "link" and x["target"] != y["target"]:
            modified.append(p)
        elif x["mode"] != y["mode"]:
            mode_changed.append(p)
    allowed = [p for p in created if any(fnmatch.fnmatch(p, g) for g in allow)]
    created = [p for p in created if p not in allowed]
    mutated = bool(created or deleted or modified or mode_changed or type_changed)
    return {
        "identical": not mutated,
        "created": created,
        "modified": modified,
        "deleted": deleted,
        "mode_changed": mode_changed,
        "type_changed": type_changed,
        "allowed_created": allowed,
        "files_before": len(b),
        "files_after": len(a),
    }


def format_report(r):
    lines = ["IDENTICAL" if r["identical"] else "MUTATED"]
    for k in ("created", "modified", "deleted", "mode_changed", "type_changed",
              "allowed_created"):
        for p in r[k]:
            lines.append(f"  {k}: {p}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot")
    s.add_argument("dir")
    s.add_argument("--out")
    c = sub.add_parser("check")
    c.add_argument("dir")
    c.add_argument("snapshot")
    c.add_argument("--allow", action="append", default=[])
    c.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.cmd == "snapshot":
        if args.out and Path(args.out).resolve().is_relative_to(Path(args.dir).resolve()):
            print("refusing to write the snapshot inside the directory it describes",
                  file=sys.stderr)
            return 2
        text = json.dumps(take(args.dir), indent=1, sort_keys=True) + "\n"
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8")
        else:
            sys.stdout.write(text)
        return 0

    before = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    result = diff(before, take(args.dir), args.allow)
    print(json.dumps(result, indent=2) if args.json else format_report(result))
    return 0 if result["identical"] else 1


if __name__ == "__main__":
    sys.exit(main())
