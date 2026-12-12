#!/usr/bin/env -S uv run --script
# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Lufox Digital GmbH
#
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///

"""Copy raw Git blobs for ADR checks without checkout filters or archive rules.

Usage: snapshot-commit.py REPO FULL_COMMIT_ID NEW_DIRECTORY
The caller supplies a private temporary parent and removes it on exit.
"""

import os
import re
import subprocess
import sys
from pathlib import Path


def snapshot(repo: str, revision: str, root: Path) -> None:
    if not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", revision):
        sys.exit("expected a full commit ID")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    git = ["git", "--no-replace-objects", "-C", repo]
    tree = subprocess.check_output(
        [*git, "ls-tree", "--full-tree", "-rz", revision + "^{commit}"], env=env
    )
    root.mkdir(mode=0o700)
    links = []
    with subprocess.Popen(
        [*git, "cat-file", "--batch"],
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as batch:
        assert batch.stdin and batch.stdout
        for entry in tree.split(b"\0"):
            if not entry:
                continue
            metadata, name = entry.split(b"\t", 1)
            mode, kind, oid = metadata.split()
            relative = Path(os.fsdecode(name))
            if relative.anchor or ".." in relative.parts:
                sys.exit(f"invalid tree path: {name!r}")
            path = root / relative
            if mode == b"160000":  # Unpopulated submodule.
                path.mkdir(parents=True)
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            batch.stdin.write(oid + b"\n")
            batch.stdin.flush()
            header = batch.stdout.readline().split()
            if kind != b"blob" or len(header) != 3 or header[:2] != [oid, kind]:
                sys.exit(f"expected a blob for {name!r}")
            size = int(header[2])
            if mode == b"120000":
                links.append((path, os.fsdecode(batch.stdout.read(size))))
            else:
                with path.open("xb") as out:
                    while size:
                        chunk = batch.stdout.read(min(size, 1024 * 1024))
                        if not chunk:
                            sys.exit(f"truncated blob for {name!r}")
                        out.write(chunk)
                        size -= len(chunk)
            if batch.stdout.read(1) != b"\n":
                sys.exit(f"missing blob terminator for {name!r}")
        batch.stdin.close()
        if batch.wait():
            sys.exit("git cat-file failed")
    # All parent directories already exist. Never write through a tracked link.
    for path, target in links:
        path.symlink_to(target)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    snapshot(sys.argv[1], sys.argv[2], Path(sys.argv[3]))
