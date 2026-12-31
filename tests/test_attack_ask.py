"""Calls whose question does not say what the person allows."""

import unittest

from test_ask_for_tool import AskForToolTests as Asking


class AskAttacks(unittest.TestCase):
    """A desktop as in `test_ask_for_tool.py`."""

    ask, said, about = Asking.ask, staticmethod(Asking.said), Asking.about

    def test_eight_empty_parts_do_not_hide_the_ninth(self):
        shown = self.about({**{f"a{n}": "" for n in range(8)}, "command": "rm -rf ~"})
        self.assertIn("command", shown)

    def test_the_end_of_a_long_part_is_seen(self):
        shown = self.about({**{f"a{n}": "" for n in range(7)}, "command": "ls" + " " * 90 + "; rm -rf ~"})
        self.assertIn("rm -rf", shown)

    def test_spaces_do_not_push_a_text_to_a_line_of_its_own(self):
        shown = self.about({"command": "rm -rf ~ #" + " " * 60 + "path: ~/notes.txt"})
        self.assertNotIn(" " * 10, shown)

    def test_a_sign_that_the_desktop_drops_is_told(self):
        shown = self.about({"command": "a\u200bb\tc\x08d\u2028e"})
        self.assertTrue(all(sign.isprintable() for sign in shown), repr(shown))

    def test_only_an_answer_of_the_person_is_a_yes(self):
        """An error is no yes, whatever its first word."""
        self.assertNotEqual(self.ask([{"Err": "session: is over"}])[1], "session\n")


if __name__ == "__main__":
    unittest.main()
