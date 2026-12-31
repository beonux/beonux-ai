# SPDX-FileCopyrightText: 2026 Sebastien Rousseau and Beonux contributors
# SPDX-License-Identifier: MIT OR Apache-2.0
"""The check that reads what passmcp says about beonux-agent."""

import contextlib
import copy
import io
import json
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/check_agent_server.py"
NAMES = ("connectivity", "protocol", "catalog", "execution", "performance")
GOOD = {
    "counts": {"pass": 39},
    "score": {"total": 97.5, "categories": [{"name": name, "assessed": True} for name in NAMES]},
}


def changed(part: int, **values) -> dict:
    """The good report with one part changed."""
    report = copy.deepcopy(GOOD)
    report["score"]["categories"][part].update(values)
    return report


class AgentServerCheck(unittest.TestCase):
    """Only the missing desktop is excused."""

    def ended(self, text: str) -> tuple[object, str]:
        """How the script ends when passmcp prints this."""
        with tempfile.TemporaryDirectory() as folder:
            program = Path(folder, "passmcp")
            program.write_text(f"#!/bin/sh\ncat <<'END'\n{text}\nEND\n")
            program.chmod(0o755)
            out = io.StringIO()
            with mock.patch("sys.argv", [str(SCRIPT), str(program)]), contextlib.redirect_stdout(out):
                with self.assertRaises(SystemExit) as end:
                    runpy.run_path(str(SCRIPT), run_name="__main__")
            return end.exception.code, out.getvalue()

    def test_a_server_without_a_fault_passes_the_agent_check(self):
        self.assertEqual(self.ended(json.dumps(GOOD)), (0, "beonux-agent: 39 checks passed, 97.5 of 100 without a desktop\n"))

    def test_a_tool_that_misses_its_desktop_is_no_fault(self):
        report = changed(3, deductions=["-5 execution.tools: 0 ok", "-5 execution.error_guidance: no desktop"])
        self.assertEqual(self.ended(json.dumps(report))[0], 0)

    def test_any_other_remark_of_passmcp_fails(self):
        remark = "-5 protocol.deprecated_features: still answers initialize"
        self.assertEqual(self.ended(json.dumps(changed(1, deductions=[remark]))), (1, remark + "\n"))

    def test_a_part_that_passmcp_left_out_fails(self):
        self.assertEqual(self.ended(json.dumps(changed(2, assessed=False))), (1, "catalog was not checked\n"))

    def test_a_failed_check_of_passmcp_fails(self):
        self.assertEqual(self.ended(json.dumps({**GOOD, "counts": {"pass": 38, "fail": 1}})), (1, "1 checks failed\n"))

    def test_a_passmcp_without_a_report_fails(self):
        code, told = self.ended("nothing")
        self.assertEqual((code, told.startswith("passmcp gave no report")), (1, True))
