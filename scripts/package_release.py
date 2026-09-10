#!/usr/bin/env python3
"""Package committed Humane source, excluding unrelated working-tree files.

Usage: python3 scripts/package_release.py --ref HEAD --out-dir /tmp/humane-release
The ZIP has the plugin manifest, skills, guidance and license at its root.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def package(ref, out_dir):
    commit = subprocess.check_output(
        ["git", "rev-parse", "--verify", f"{ref}^{{commit}}"], cwd=ROOT, text=True
    ).strip()
    manifest = json.loads(subprocess.check_output(
        ["git", "show", f"{commit}:humane/.claude-plugin/plugin.json"], cwd=ROOT
    ))
    version = manifest["version"]
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    archive = out_dir / f"humane-{version}.zip"
    if archive.exists():
        raise FileExistsError(f"Refusing to overwrite {archive}")
    subprocess.run(
        ["git", "archive", "--format=zip", f"--output={archive}", f"{commit}:humane"],
        cwd=ROOT, check=True,
    )
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        required = {".claude-plugin/plugin.json", "AGENTS.md", "README.md", "LICENSE"}
        if not required.issubset(names):
            raise ValueError(f"Missing package files: {required - set(names)}")
        forbidden = {".env", ".git", ".beads", ".enzyme", "__pycache__", ".pytest_cache", "outputs"}
        if any(forbidden.intersection(Path(n).parts) or n.endswith(".pyc") for n in names):
            raise ValueError("Archive contains an excluded runtime or local-work file")
        skills = sorted(n.split("/")[1] for n in names
                        if n.startswith("skills/") and n.count("/") == 2 and n.endswith("/SKILL.md"))
        if len(skills) != 21:
            raise ValueError(f"Expected the consolidated 21 skills, found {len(skills)}")
        if z.testzip() is not None:
            raise ValueError("Archive CRC verification failed")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    checksum = archive.with_suffix(".zip.sha256")
    checksum.write_text(f"{digest}  {archive.name}\n")
    return {"commit": commit, "version": version, "skills": skills,
            "archive": str(archive), "sha256": digest, "checksum": str(checksum)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    print(json.dumps(package(args.ref, args.out_dir), indent=2))
