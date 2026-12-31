#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau and Beonux contributors
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Check an installation: exactly the files that belong there, and two programs that start from where they are.

    scripts/check_install.py STAGE PREFIX
"""

import subprocess
import sys
from pathlib import Path

PROGRAMS = ("beonux-assist", "beonux-agent")
UNDER_PREFIX = {
    "lib/beonux-ai/beonux_agent/__init__.py", "lib/beonux-ai/beonux_agent/desktop.py", "lib/beonux-ai/beonux_agent/picture.py",
    "lib/beonux-ai/beonux_agent/server.py", "lib/beonux-ai/beonux_agent/tools.py",
    "share/applications/beonux-ai-setup.desktop", "share/beonux/ai/help.json",
    "share/licenses/beonux-ai/LICENSE", "share/licenses/beonux-ai/MIT.txt", "share/licenses/beonux-ai/Apache-2.0.txt",
    *(place.format(name) for name in PROGRAMS for place in (
        "bin/{}", "share/man/man1/{}.1", "share/bash-completion/completions/{}",
        "share/fish/vendor_completions.d/{}.fish", "share/zsh/site-functions/_{}")),
}
# The guard of tools looks for this program only here.
ASK = "usr/lib/tunnelward/ask"
SERVICE, PLUGIN = "usr/lib/systemd/user/beonux-ai.service", "usr/lib/beonux-shell/PLUGINS/BeonuxAI/"


def faults_in(stage: Path, prefix: str) -> list[str]:
    """What is wrong with the files under `stage`."""
    home = prefix.strip("/")
    found = {str(path.relative_to(stage)) for path in stage.rglob("*") if path.is_file()}
    wanted = {SERVICE, ASK, f"{PLUGIN}plugin.json", *(f"{home}/{name}" for name in UNDER_PREFIX)}
    others = {name for name in found - wanted if not name.startswith(PLUGIN)}
    if wanted - found or others:
        return [f"missing {sorted(wanted - found)}, not expected {sorted(others)}"]
    faults = []
    for name in PROGRAMS:
        said = subprocess.run([sys.executable, "-IB", str(stage / home / "bin" / name), "--version"], capture_output=True, text=True)
        if not said.stdout.startswith(f"{name} "):
            faults.append(f"{name} does not start: {said.stderr.strip()}")
    return faults


def main() -> int:
    """Check the installation that the command line names."""
    faults = faults_in(Path(sys.argv[1]), sys.argv[2])
    print("\n".join(faults) or f"installation in {sys.argv[2]}: every file is there, and both programs start")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
