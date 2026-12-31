#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau and Beonux contributors
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Have passmcp use beonux-agent as an agent would, and read its report.

Use: check_agent_server.py PASSMCP. No desktop runs where this check runs, so
the tools can only say that. Those two remarks are expected, and no other one.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "usr/bin/beonux-agent"
NO_DESKTOP = {"execution.tools", "execution.error_guidance"}
# A report that skipped one of these says nothing.
NEEDED = {"connectivity", "protocol", "catalog", "execution", "performance"}


def faults_in(report: dict) -> list[str]:
    """What is wrong with the server, by the report."""
    parts = report["score"]["categories"]
    judged = {part["name"] for part in parts if part["assessed"]}
    faults = [f"{name} was not checked" for name in sorted(NEEDED - judged)]
    if count := report["counts"].get("fail", 0):
        faults.append(f"{count} checks failed")
    for remark in (remark for part in parts for remark in part.get("deductions", [])):
        # "-5 protocol.deprecated_features: what was seen"
        if remark.partition(" ")[2].partition(":")[0] not in NO_DESKTOP:
            faults.append(remark)
    return faults


def main() -> int:
    """Run passmcp once. It only reads, and calls no tool that changes something."""
    command = [sys.argv[1], "check", "--stdio", "--output", "json", "--", sys.executable, "-IB", str(SERVER)]
    done = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False)
    try:
        report = json.loads(done.stdout)
    except ValueError:
        print(f"passmcp gave no report: {done.stderr[-500:]}")
        return 1
    faults = faults_in(report)
    print("\n".join(faults) if faults else f"beonux-agent: {report['counts']['pass']} checks passed, {report['score']['total']:g} of 100 without a desktop")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
