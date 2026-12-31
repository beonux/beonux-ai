# SPDX-FileCopyrightText: 2026 Sebastien Rousseau and Beonux contributors
# SPDX-License-Identifier: MIT OR Apache-2.0
"""scripts/uninstall.py takes out our files, and nothing else."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OTHERS = ("usr/bin/other", "usr/lib/beonux-ai/beonux_agent/other.py", "usr/lib/beonux-shell/PLUGINS/BeonuxAI/other.qml")


class TestUninstall(unittest.TestCase):
    """An installation in a folder of its own, with files of somebody else beside ours."""

    def setUp(self) -> None:
        """Install, and add the others."""
        self.stage = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.make("install")
        for name in OTHERS:
            (self.stage / name).write_text("not ours", encoding="utf-8")

    def make(self, part: str) -> str:
        """Call the Makefile as a person does."""
        call = ["make", "--no-print-directory", part, f"DESTDIR={self.stage}", "PREFIX=/usr"]
        return subprocess.run(call, cwd=ROOT, check=True, capture_output=True, text=True).stdout

    def test_only_the_files_of_others_are_left(self) -> None:
        """Also in a folder that is ours. A second run finds nothing, and is no error."""
        self.assertRegex(self.make("uninstall"), r"^[1-9]\d+ files taken out")
        left = sorted(str(path.relative_to(self.stage)) for path in self.stage.rglob("*") if path.is_file())
        self.assertEqual(left, sorted(OTHERS))
        self.assertIn("0 files taken out", self.make("uninstall"))

    def test_a_call_without_a_place_takes_nothing_out(self) -> None:
        """It says how it is called."""
        said = subprocess.run([sys.executable, ROOT / "scripts/uninstall.py"], capture_output=True, text=True)
        self.assertEqual((said.returncode, said.stdout), (2, ""))
        self.assertIn("ROOT PREFIX", said.stderr)


if __name__ == "__main__":
    unittest.main()
