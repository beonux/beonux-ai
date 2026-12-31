# SPDX-FileCopyrightText: 2026 Sebastien Rousseau and Beonux contributors
# SPDX-License-Identifier: MIT OR Apache-2.0
"""The manual pages, the words for Tab and the installation follow the two programs."""

import contextlib
import io
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_install  # noqa: E402
import pages  # noqa: E402

READS = {".bash": ["bash", "-n"], ".fish": ["fish", "--no-execute"], "": ["zsh", "-n"]}


def told(script: str, *words: str) -> tuple[object, str]:
    """How a script ends that is started with these words, and what it prints."""
    out = io.StringIO()
    with mock.patch("sys.argv", [script, *words]), contextlib.redirect_stdout(out), contextlib.suppress(SystemExit):
        try:
            runpy.run_path(str(ROOT / "scripts" / script), run_name="__main__")
        except SystemExit as end:
            return end.code, out.getvalue()
    raise AssertionError("a script ends with a status")


class PagesTests(unittest.TestCase):
    """What is written from the command lines."""

    def test_every_page_is_as_its_program_says(self) -> None:
        """Eight files, and none is old."""
        self.assertEqual(told("pages.py", "check"), (0, "pages: 8, as the programs say\n"))

    def test_an_old_page_is_named_and_written_again(self) -> None:
        """In a folder of its own."""
        with tempfile.TemporaryDirectory() as folder:
            texts = {"man/a.1": "new\n"}
            with mock.patch.object(pages, "ROOT", Path(folder)), mock.patch.object(pages, "pages", return_value=texts):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual([pages.main(wish) for wish in ("check", "write", "check")], [1, 0, 0])
        self.assertIn("man/a.1 is old", out.getvalue())

    def test_every_command_and_option_is_on_each_page(self) -> None:
        """Those of a command too."""
        found = pages.pages()
        for name, parser in pages.programs().items():
            texts = [found[f"man/{name}.1"].replace("\\-", "-"), *(found[f"completions/{file}"] for file in (f"{name}.bash", f"_{name}"))]
            commands = pages.commands_of(parser)
            for line in (parser, *(line for _, line in commands.values())):
                for option in pages.options_of(line):
                    for text in texts:
                        self.assertIn(option.option_strings[-1], text)
                    self.assertIn(f"-l {option.option_strings[-1][2:]}", found[f"completions/{name}.fish"])
            for command in commands:
                self.assertTrue(all(command in text for text in (*texts, found[f"completions/{name}.fish"])), command)

    def test_no_permission_is_offered_that_nothing_asks_for(self) -> None:
        """There was one to change settings, and the assistant cannot change any."""
        program = (ROOT / "usr/bin/beonux-assist").read_text(encoding="utf-8")
        offered = set(re.findall(r'^        "(allow_\w+)": ', program, re.MULTILINE))
        asked = set(re.findall(r'policy(?:\.get\(|\[)"(allow_\w+)"', program))
        self.assertTrue(offered)
        self.assertEqual(offered, asked)

    def test_a_shell_that_is_here_can_read_its_file(self) -> None:
        """bash, fish and zsh, as far as this computer has them."""
        for path in (ROOT / "completions").iterdir():
            call = READS[path.suffix]
            if shutil.which(call[0]):
                read = subprocess.run([*call, str(path)], capture_output=True, text=True)
                self.assertEqual((read.returncode, read.stderr), (0, ""), path.name)

    def test_bash_offers_the_options_of_the_command_that_is_typed(self) -> None:
        """And the commands before one is typed."""
        for typed, wanted in (("beonux-assist po", "policy"), ("beonux-assist setup --f", "--force"), ("beonux-agent --v", "--version")):
            words = typed.split()
            file = (ROOT / f"completions/{words[0]}.bash").read_text(encoding="utf-8").replace("local words", ":")
            script = (f"complete() {{ :; }}\nmapfile() {{ :; }}\n{file}\nCOMP_WORDS=({typed}); COMP_CWORD={len(words) - 1}; "
                      f"_{words[0].replace('-', '_')}; compgen -W \"$words\" -- {words[-1]}")
            said = subprocess.run(["bash", "-c", script], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(said.stdout.split(), [wanted], said.stderr)


class InstallTests(unittest.TestCase):
    """What `make install` puts on a computer."""

    def setUp(self) -> None:
        """An installation under /opt/own."""
        self.stage = Path(self.enterContext(tempfile.TemporaryDirectory()))
        subprocess.run(["make", "--no-print-directory", "install", f"DESTDIR={self.stage}", "PREFIX=/opt/own"], cwd=ROOT, check=True)

    def test_a_whole_installation_is_accepted(self) -> None:
        """All files are there, and both programs start from it."""
        self.assertEqual(told("check_install.py", str(self.stage), "/opt/own")[0], 0)

    def test_a_missing_or_strange_file_is_named(self) -> None:
        """Both at once."""
        page = self.stage / "opt/own/share/man/man1/beonux-agent.1"
        page.rename(page.with_name("other.1"))
        self.assertRegex(check_install.faults_in(self.stage, "/opt/own")[0], r"missing .*beonux-agent\.1'\], not expected .*other\.1'\]")

    def test_a_program_that_does_not_start_is_named(self) -> None:
        """Its last words are told."""
        (self.stage / "opt/own/bin/beonux-agent").write_text("raise SystemExit('broken')\n", encoding="utf-8")
        out = io.StringIO()
        with mock.patch("sys.argv", ["check", str(self.stage), "/opt/own"]), contextlib.redirect_stdout(out):
            self.assertEqual(check_install.main(), 1)
        self.assertIn("beonux-agent does not start: broken", out.getvalue())


if __name__ == "__main__":
    unittest.main()
