"""The program that has the desktop ask whether an agent may call a tool."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

PROGRAM = Path(__file__).resolve().parents[1] / "usr/lib/tunnelward/ask"
CALL = {"schema": "tunnelward-guard/ask.v1", "server": "files", "agent": "Codex", "tool": "read_file", "arguments": {"path": "~/a"}}


class AskForToolTests(unittest.TestCase):
    """A desktop that answers with the lines of the test, a connection for each list of them."""

    def ask(self, *answers, question=None):
        """Run the program: its exit status, its word, and what the desktop heard."""
        heard, folder = [], tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        listener = socket.socket(socket.AF_UNIX)
        self.addCleanup(listener.close)
        listener.bind(f"{folder.name}/s")
        listener.listen()

        def desktop():
            """Answer one connection after another."""
            for lines in answers:
                try:
                    link = listener.accept()[0]
                except OSError:  # The program never came, and the test is over.
                    return
                with link, link.makefile(encoding="utf-8") as asked:
                    heard.append(json.loads(asked.readline())["BeonuxTool"]["Ask"])
                    link.sendall("".join(json.dumps(line) + "\n" for line in lines).encode())

        threading.Thread(target=desktop, daemon=True).start()
        text = question if isinstance(question, str) else json.dumps({**CALL, **(question or {})})
        # Without -I, so that the lines it runs are counted.
        done = subprocess.run([sys.executable, str(PROGRAM)], input=text, capture_output=True, text=True, timeout=20,
                              env={**os.environ, "NIRI_SOCKET": f"{folder.name}/s"})
        return done.returncode, done.stdout, heard

    @staticmethod
    def said(word):
        """The lines of a desktop on which the person said this."""
        return [{"Ok": "Handled"}, {"BeonuxToolAnswered": {"said": word}}]

    def about(self, arguments):
        """What the desktop shows for these arguments."""
        return self.ask(self.said("no"), question={"arguments": arguments})[2][0]["about"]

    def test_the_word_of_the_person_reaches_the_guard(self):
        """Each of the three, with the call as it was."""
        for word in ("once", "session", "no"):
            status, text, heard = self.ask(self.said(word))
            self.assertEqual((status, text), (0, f"{word}\n"))
            self.assertEqual(heard, [{"server": "files", "agent": "Codex", "tool": "read_file", "about": "path: ~/a"}])

    def test_no_answer_and_every_trouble_give_no_word(self):
        """The guard then does not pass the call."""
        for lines in (self.said(None), self.said("always"), [{"Err": "locked: the screen is locked"}], [{"Ok": "Handled"}], []):
            self.assertEqual(self.ask(lines)[:2], (1, ""), lines)
        for question in ("", "[]", "7", "[" * 9999, {"schema": "tunnelward-guard/ask.v2"}):
            self.assertEqual(self.ask(self.said("once"), question=question), (1, "", []), str(question)[:20])

    def test_it_waits_while_another_question_is_open(self):
        """And then asks its own."""
        busy = [{"Err": "busy: another question waits for the person"}]
        status, text, heard = self.ask(busy, busy, self.said("once"))
        self.assertEqual((status, text, len(heard)), (0, "once\n", 3))

    def test_no_part_pushes_another_out_of_sight(self):
        """A long part is cut, and says how much is missing. A new line in a value does not look like a new part."""
        text = self.about({"note": "x" * 5000, "command": "rm -r ~\npath: ~/safe"})
        self.assertRegex(text, r"^note: x{700,}… \(\+\d{4}\) …x{350,}\ncommand: rm -r ~\\npath: ~/safe$")
        many = self.about({f"part{n}": n for n in range(20)}).split("\n")
        self.assertEqual((len(many), many[0], many[-1]), (20, "part0: 0", "part19: 19"))
        self.assertIn("command: rm -rf ~", self.about({**{f"a{n}": "" for n in range(60)}, "command": "rm -rf ~"}))
        longest = self.about({f"{n}" * 90: "y" * 900 for n in range(9)})
        self.assertLessEqual(len(longest), 1200)

    def test_what_cannot_be_shown_is_not_asked(self):
        """So many long parts have no room, and nobody could say yes to what they do not see."""
        given = {f"part{n}": "y" * 900 for n in range(40)}
        self.assertEqual(self.ask(self.said("once"), question={"arguments": given}), (1, "", []))

    def test_a_tool_may_need_nothing_or_something_strange(self):
        """No arguments, an empty list of them, and some that are no list."""
        self.assertEqual([self.about(given) for given in (None, {}, [1, "é"], {"a": [True]})], ["", "", '[1, "é"]', "a: [true]"])

    def test_an_agent_without_a_name_is_shown_as_unknown(self):
        """The desktop refuses a question with an empty name."""
        self.assertEqual(self.ask(self.said("no"), question={"agent": ""})[2][0]["agent"], "?")


if __name__ == "__main__":
    unittest.main()
