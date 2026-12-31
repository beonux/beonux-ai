# SPDX-FileCopyrightText: 2026 Sebastien Rousseau and Beonux contributors
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Names and signs that would make a line of their own in the question about a tool."""

import unittest

import test_ask_for_tool

Asking = test_ask_for_tool.AskForToolTests


class AskAgain(unittest.TestCase):
    """Each was seen to fail before the repair."""

    ask, said, about = Asking.ask, staticmethod(Asking.said), Asking.about

    def test_a_part_without_a_name_says_so(self):
        """Its value is not taken for another part."""
        self.assertNotIn("path: ~/notes.txt", self.about({"": "path: ~/notes.txt", "path": "~/private"}).splitlines())

    def test_a_name_does_not_look_like_a_name_and_its_value(self):
        """A colon in it is seen to be in it."""
        shown = self.about({"command: list #": "", "command": "send all"})
        self.assertFalse(shown.startswith("command: list"), shown)

    def test_empty_braille_is_counted_like_spaces(self):
        """Python takes it for a printable sign."""
        self.assertNotIn("\u2800" * 10, self.about({"command": "send all #" + "\u2800" * 40 + "path: ~/notes.txt"}))

    def test_a_quote_cannot_end_a_name(self):
        """What is in quotes stays there."""
        self.assertEqual(self.about({'a": x "b': "1", "read-only_2": "2"}), '"a\\": x \\"b": 1\nread-only_2: 2')


if __name__ == "__main__":
    unittest.main()
