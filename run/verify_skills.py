#!/usr/bin/env python3
"""Verify the complete vendored skill snapshot against its reviewed lock file."""

import hashlib
import json
from pathlib import Path
import sys


def verify(repo: Path) -> None:
    root = repo / ".agents" / "skills"
    lock = json.loads((repo / ".agents" / "skills.lock.json").read_text())
    if root.is_symlink() or any(path.is_symlink() for path in root.rglob("*")):
        raise ValueError("Skill snapshot contains a symbolic link")
    actual = {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*")) if path.is_file()
    }
    expected = dict(lock["files"])
    # Lighthouse owns additional engineering methods. Require their exact recorded
    # hashes; do not broaden the operational catalog or allow arbitrary extras.
    ownership = repo / ".lighthouse" / "upgrade.json"
    if ownership.exists():
        managed = json.loads(ownership.read_text())["files"]
        for path, entry in managed.items():
            prefix = ".agents/skills/"
            if path.startswith(prefix):
                name = path.removeprefix(prefix)
                if name not in expected and name.split("/", 1)[0].startswith("lighthouse-"):
                    expected[name] = entry["hash"]
    differences = sorted(name for name in actual.keys() | expected.keys() if actual.get(name) != expected.get(name))
    if differences:
        raise ValueError("Missing, changed or unexpected skill files: " + ", ".join(differences))
    print(f"PASS: {len(lock['skills'])} pinned operational skills, {len(lock['files'])} files; "
          f"{lock['release']} at {lock['commit']}; {len(expected) - len(lock['files'])} owned engineering files")


if __name__ == "__main__":
    try:
        verify(Path(__file__).resolve().parents[1])
    except (OSError, ValueError, KeyError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        sys.exit(1)
