# SPDX-FileCopyrightText: 2026 Sebastien Rousseau and Beonux contributors
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Run a shell program of this repository with stand-ins for programs of the system."""
import os
import subprocess
from pathlib import Path


def folder_of(folder: Path, **programs: str) -> str:
    """A search path that finds these programs first."""
    folder.mkdir(parents=True)
    for name, body in programs.items():
        path = folder / name
        path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        path.chmod(0o755)
    return f"{folder}:{os.environ['PATH']}"


def run(*words: str, script: Path, **more: str) -> subprocess.CompletedProcess[str]:
    """Run the program, with what the system tells it."""
    return subprocess.run(["bash", str(script), *words], capture_output=True, text=True,
                          env=os.environ | more, check=False)
