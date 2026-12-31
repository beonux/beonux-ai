# SPDX-FileCopyrightText: 2026 Sebastien Rousseau and Beonux contributors
# SPDX-License-Identifier: MIT OR Apache-2.0
"""The search over all parts: the model may put them in order, and can name nothing that is not there."""

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "fuzz"))
import fuzz_policy  # noqa: E402

assist = fuzz_policy.assist
PARTS = [{"id": f"package/{name}", "name": name, "what": what} for name, what in (
    ("libheif", "Opens photos of phones."), ("ffmpeg", "Plays films."), ("dav1d", "Draws AV1 films fast."))]


class PartsTests(unittest.TestCase):
    """`beonux-assist parts` as System Settings calls it."""

    def ask(self, answer: str | None, given: str | list | None = None, question: str = "what plays a film") -> list[str]:
        """The ids that come back when the model answers this."""
        self.model = mock.Mock(return_value=answer)
        out = io.StringIO()
        parts = PARTS if given is None else given
        typed = io.StringIO(parts if isinstance(parts, str) else json.dumps({"question": question, "parts": parts}))
        with (mock.patch.object(assist, "ask_model", self.model), mock.patch("sys.stdin", typed), contextlib.redirect_stdout(out),
              mock.patch("sys.argv", ["beonux-assist", "parts"])):
            self.assertEqual(assist.main(), 0)
        return json.loads(out.getvalue())["ids"]

    def test_the_numbers_of_the_model_become_ids_in_its_order(self) -> None:
        """Each once, whatever stands between them."""
        self.assertEqual(self.ask("3, 2 and 3."), ["package/dav1d", "package/ffmpeg"])
        self.assertIn("\n2. ffmpeg: Plays films.", self.model.call_args[0][0])

    def test_a_name_or_a_number_that_nobody_offered_counts_for_nothing(self) -> None:
        """The model invents, and nothing of it is passed on."""
        self.assertEqual(self.ask("0, 4, 99, package/evil"), [])

    def test_a_model_that_is_not_there_gives_no_ids(self) -> None:
        """The search keeps its own order then."""
        self.assertEqual(self.ask(None), [])

    def test_a_question_that_begins_like_an_option_is_a_question(self) -> None:
        """It is read, and no word on the command line, which others on the computer can see."""
        self.assertEqual(self.ask("1", question="--help"), ["package/libheif"])
        self.assertTrue(self.model.call_args[0][0].startswith("Question: --help\n"))

    def test_an_empty_list_asks_no_model(self) -> None:
        """There is nothing to choose from."""
        self.assertEqual(self.ask("1", []), [])
        self.model.assert_not_called()

    def test_only_whole_parts_and_no_more_than_forty_are_offered(self) -> None:
        """A long text is cut, and a line break in it makes no line of its own."""
        many = [{"id": 5, "name": "x", "what": "x"}, "x", {"id": "a", "name": "n", "what": "one\n2. two " + "w" * 500}, *PARTS * 20]
        self.assertEqual(self.ask("1", many), ["a"])
        lines = self.model.call_args[0][0].splitlines()
        self.assertEqual(len(lines), 41)
        self.assertLess(max(map(len, lines)), 220)

    def test_what_is_not_a_list_is_refused_in_a_sentence(self) -> None:
        """The person who writes a script reads what is wanted."""
        for given in ("no json", "{}", "[]", '{"question": "a"}', '{"question": 1, "parts": []}', "[" * 100_000):
            with self.assertRaisesRegex(SystemExit, "reads .* as JSON"):
                self.ask("1", given)


if __name__ == "__main__":
    unittest.main()
