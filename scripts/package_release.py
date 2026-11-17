#!/usr/bin/env python3
"""Package committed Humane source, excluding unrelated working-tree files.

Usage: python3 scripts/package_release.py --ref HEAD --out-dir /tmp/humane-release [--plugin humane-craft]
The ZIP has the plugin manifest, skills, guidance and license at its root.
humane (core) and humane-craft are packaged separately, one archive each.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]

# What each plugin must contain, and how many skills it ships.
PLUGINS = {
    "humane": {"required": {".claude-plugin/plugin.json", "AGENTS.md", "README.md", "LICENSE"},
               "skills": 17},
    "humane-craft": {"required": {".claude-plugin/plugin.json", "README.md", "LICENSE"},
                     "skills": 4},
}


def package(ref, out_dir, plugin="humane"):
    spec = PLUGINS[plugin]
    commit = subprocess.check_output(
        ["git", "rev-parse", "--verify", f"{ref}^{{commit}}"], cwd=ROOT, text=True
    ).strip()
    manifest = json.loads(subprocess.check_output(
        ["git", "show", f"{commit}:{plugin}/.claude-plugin/plugin.json"], cwd=ROOT
    ))
    version = manifest["version"]
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    archive = out_dir / f"{plugin}-{version}.zip"
    if archive.exists():
        raise FileExistsError(f"Refusing to overwrite {archive}")
    subprocess.run(
        ["git", "archive", "--format=zip", f"--output={archive}", f"{commit}:{plugin}"],
        cwd=ROOT, check=True,
    )
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        required = spec["required"]
        if not required.issubset(names):
            raise ValueError(f"Missing package files: {required - set(names)}")
        forbidden = {".env", ".git", ".beads", ".enzyme", "__pycache__", ".pytest_cache", "outputs"}
        if any(forbidden.intersection(Path(n).parts) or n.endswith(".pyc") for n in names):
            raise ValueError("Archive contains an excluded runtime or local-work file")
        skills = sorted(n.split("/")[1] for n in names
                        if n.startswith("skills/") and n.count("/") == 2 and n.endswith("/SKILL.md"))
        if len(skills) != spec["skills"]:
            raise ValueError(f"Expected {spec['skills']} skills in {plugin}, found {len(skills)}")
        if z.testzip() is not None:
            raise ValueError("Archive CRC verification failed")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    checksum = archive.with_suffix(".zip.sha256")
    checksum.write_text(f"{digest}  {archive.name}\n")
    return {"plugin": plugin, "commit": commit, "version": version, "skills": skills,
            "archive": str(archive), "sha256": digest, "checksum": str(checksum)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--plugin", choices=sorted(PLUGINS), default="humane")
    args = parser.parse_args()
    print(json.dumps(package(args.ref, args.out_dir, args.plugin), indent=2))
