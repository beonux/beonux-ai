"""The two reports about this repository: what they say, and how they fail."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import observability  # noqa: E402
import sbom  # noqa: E402


def printed(main, *args: str) -> tuple[int, str]:
    """Run a report, and return its status and what it printed."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        status = main(list(args))
    return status, out.getvalue()


class TestReports(unittest.TestCase):
    """Telemetry and the list of files."""

    def test_the_report_describes_this_repository(self) -> None:
        """It describes this repository, and refuses another format."""
        status, text = printed(observability.main, "--compact")
        self.assertEqual(status, 0)
        report = observability.parse_telemetry_json(text)
        self.assertEqual(report["repository"], ROOT.name)
        self.assertTrue(report["workflows_sha_pinned"])
        with self.assertRaises(ValueError):
            observability.parse_telemetry_json('{"schema": "other"}')

    def test_open_proofs_and_loose_workflows_are_reported(self) -> None:
        """An unfinished proof and an action without a fixed version are reported."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertEqual(observability.workflow_count_and_pinning(root), (0, False))
            flow = root / ".github/workflows/a.yml"
            flow.parent.mkdir(parents=True)
            for text in ("name: a\n", "permissions:\nuses: actions/checkout@v4\n"):
                flow.write_text(text, encoding="utf-8")
                self.assertEqual(observability.workflow_count_and_pinning(root), (1, False))
            (root / "proofs").mkdir()
            (root / "proofs/A.lean").write_text("theorem a : True := sorry\n", encoding="utf-8")
            self.assertEqual(observability.count_lean_theorems(root), (1, False))

    def test_the_list_of_files_is_the_same_every_time(self) -> None:
        """It is the same every time, inside and outside Git, and a difference is an error."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "a.txt").write_text("a\n", encoding="utf-8")
            self.assertEqual(sbom.compared_builds(root)[:2], (True, 1))
            target = root / "new/list.json"
            self.assertEqual(printed(sbom.main, "--output", str(target))[0], 0)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["spdxVersion"], "SPDX-2.3")
        self.assertIn("PASS", printed(sbom.main, "--verify")[1])
        with mock.patch.object(sbom, "compared_builds", return_value=(False, 0, "")):
            self.assertEqual(printed(sbom.main, "--verify")[0], 1)
