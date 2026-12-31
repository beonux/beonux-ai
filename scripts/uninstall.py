#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau and Beonux contributors
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Take out what `make install` put there: each file by its exact name, and never a folder.

    scripts/uninstall.py ROOT PREFIX

The names come from an installation into an empty folder, so there is no second list that could be out of date.
ROOT is DESTDIR, or / for this computer. The model and what a person chose are not part of the installation: they stay.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]


def installed(prefix: str) -> list[Path]:
    """The name of every file that `make install` writes, below the root."""
    with tempfile.TemporaryDirectory() as stage:
        subprocess.run(["make", "--no-print-directory", "install", f"DESTDIR={stage}", f"PREFIX={prefix}"], cwd=HERE, check=True)
        return sorted(path.relative_to(stage) for path in Path(stage).rglob("*") if path.is_file())


def main(words: list[str]) -> int:
    """Take the files out, and say how many there were."""
    if len(words) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    there = [Path(words[0]) / name for name in installed(words[1])]
    gone = [path for path in there if path.is_file()]
    for path in gone:
        path.unlink()
    print(f"{len(gone)} files taken out. The model and your choices stay.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
