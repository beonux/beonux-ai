"""beonux-agent clicks and types only with a yes to that, and only on what the agent has seen."""

from __future__ import annotations

import time
import unittest
from unittest import mock

import desktop_double as double
from beonux_agent import desktop as real
from beonux_agent import tools
from desktop_double import OK, YES

LOOKS = {"Ask": {"name": "tester", "use": False}}
USES = {"Ask": {"name": "tester", "use": True}}
CLICK = {"Click": {"button": "left", "count": 1, "picture": 7, "x": 120, "y": 80}}
AT = {"picture": 7, "x": 120, "y": 80}
WINDOWS = {"Ok": {"Windows": []}}
DONE = {"done": True}


def refusal(word):
    """What the desktop answers when it does not do it."""
    return {"Err": f"{word}: the reason"}


class Acting(unittest.TestCase):
    """What reaches the desktop, and what the agent hears."""

    def setUp(self):
        self.desktop, self.agent = double.start(self)

    def test_each_tool_sends_what_it_was_told(self):
        self.desktop.plan = [YES, *([OK] for _ in range(6))]
        self.assertEqual(self.agent.use("click", **AT), DONE)
        self.assertEqual(self.agent.use("click", **AT, button="right", count=2), DONE)
        self.assertEqual(self.agent.use("scroll", **AT, down=-3), DONE)
        self.assertEqual(self.agent.use("type_text", text="a\n\té"), {"letters": 4})
        self.assertEqual(self.agent.use("press_keys", keys="Ctrl+S"), DONE)
        self.assertEqual(self.agent.use("use_window", window=12), DONE)
        self.assertEqual(
            self.desktop.heard,
            [
                USES,
                CLICK,
                {"Click": {"button": "right", "count": 2, **AT}},
                {"Scroll": {"down": -3, "right": 0, **AT}},
                {"Type": {"text": "a\n\té"}},
                {"Press": {"keys": "Ctrl+S"}},
                {"Focus": {"window": 12}},
            ],
        )

    def test_wrong_values_never_reach_the_desktop(self):
        wrong = (
            ("click", {"picture": 7, "x": 1}, "click needs y."),
            ("click", {}, "click needs picture and x and y."),
            ("click", {**AT, "x": -1}, "x must be a whole number."),
            ("click", {**AT, "button": "fourth"}, "button must be left or right or middle."),
            ("click", {**AT, "button": ["left"]}, "button must be left or right or middle."),
            ("click", {**AT, "count": 4}, "count must be a whole number from 1 to 3."),
            ("scroll", {**AT, "down": 21}, "down must be a whole number from -20 to 20."),
            ("scroll", AT, "Give down or right a number that is not 0."),
            ("type_text", {"text": ""}, "text must be a text of 1 to 4000 letters"),
            ("type_text", {"text": "a" * 4001}, "text must be a text of 1 to 4000 letters"),
            ("type_text", {"text": "\x1b[2J"}, "text must be a text of 1 to 4000 letters"),
            ("type_text", {"text": 7}, "text must be a text of 1 to 4000 letters"),
            ("press_keys", {"keys": "a" * 41}, "keys must be a text of 1 to 40 letters"),
            ("use_window", {}, "use_window needs window."),
        )
        for tool, given, sentence in wrong:
            with self.subTest(tool=tool, given=given):
                self.assertTrue(self.agent.use(tool, **given).startswith(sentence))
        self.assertEqual(self.desktop.heard, [])

    def test_a_long_text_goes_in_pieces(self):
        self.desktop.plan = [YES, [OK], [OK], [OK]]
        start = time.monotonic()
        self.assertEqual(self.agent.use("type_text", text="é" * 50), {"letters": 50})
        self.assertGreaterEqual(time.monotonic() - start, 2 * tools.PAUSE, "an app has time to answer")
        self.assertEqual([len(sent["Type"]["text"]) for sent in self.desktop.heard[1:]], [20, 20, 10])

    def test_stop_ends_the_pause_between_two_pieces(self):
        self.desktop.plan = [YES, [OK, "ended stopped"]]
        with mock.patch.object(tools, "PAUSE", 0.2):
            told = self.agent.use("type_text", text="a" * 50)
        self.assertEqual(told, f"20 of 50 letters arrived. {real.TOLD['stopped']}")
        self.assertEqual(len(self.desktop.heard), 2)

    def test_no_time_is_lost_after_the_last_letter(self):
        self.desktop.plan = [YES, [OK]]
        with mock.patch.object(tools, "PAUSE", 60):
            self.assertEqual(self.agent.use("type_text", text="a" * 20), {"letters": 20})

    def test_a_text_ends_at_the_first_refusal(self):
        self.desktop.plan = [YES, [OK], [refusal("untypable")]]
        told = self.agent.use("type_text", text="a" * 50)
        self.assertEqual(told, "20 of 50 letters arrived. the reason")
        self.assertEqual(len(self.desktop.heard), 3)

    def test_a_touch_ends_a_text_and_asks_for_a_picture(self):
        self.desktop.plan = [YES, [OK, "paused", "working"]]
        told = self.agent.use("type_text", text="a" * 50)
        self.assertEqual(told, f"20 of 50 letters arrived. {real.TOLD['touched']}")
        self.assertEqual(len(self.desktop.heard), 2)

    def test_a_refusal_of_the_desktop_is_a_sentence(self):
        for word in ("changed", "off_limits", "terminal"):
            self.desktop.plan = [[refusal(word)]] if self.desktop.heard else [YES, [refusal(word)]]
            with self.subTest(word):
                self.assertEqual(self.agent.use("click", **AT), real.TOLD[word])

    def test_nobody_claims_that_a_lost_click_was_not_done(self):
        self.desktop.plan = [YES, None, YES, ["strange", 5]]
        for word in ("gone", "strange"):
            with self.subTest(word):
                self.assertEqual(self.agent.use("click", **AT), f"{real.TOLD[word]} {real.PERHAPS}")


class Terminals(Acting):
    """Each terminal is a question of its own."""

    ASK = {"Terminal": {"window": 4}}

    def test_a_yes_to_a_terminal_is_waited_for(self):
        self.desktop.plan = [YES, [refusal("asking"), "asked", "working"], [OK], [self.desktop.save_picture()]]
        self.assertEqual(self.agent.use("use_terminal", window=4), DONE)
        self.assertEqual(self.agent.use("take_picture", window=4)["picture"], 1)
        self.assertEqual(self.desktop.heard[:3], [LOOKS, self.ASK, self.ASK])

    def test_a_terminal_that_has_its_yes_is_not_asked_about(self):
        self.desktop.plan = [YES, [OK]]
        self.assertEqual(self.agent.use("use_terminal", window=4), DONE)
        self.assertEqual(self.desktop.heard, [LOOKS, self.ASK])

    def test_a_no_to_a_terminal_leaves_the_permission(self):
        self.desktop.plan = [YES, [refusal("asking"), "asked", "paused"], [refusal("no_terminal"), "working"], [WINDOWS]]
        self.assertEqual(self.agent.use("use_terminal", window=4), real.TOLD["no_terminal"])
        self.assertEqual(self.agent.use("list_windows"), {"windows": []})

    def test_a_window_that_only_a_person_uses_brings_no_question(self):
        self.desktop.plan = [YES, [refusal("off_limits")]]
        self.assertEqual(self.agent.use("use_terminal", window=4), real.TOLD["off_limits"])
        self.assertEqual(self.desktop.heard, [LOOKS, self.ASK])

    def test_nobody_answers_the_question_about_a_terminal(self):
        self.desktop.plan = [YES, [refusal("asking"), "asked"]]
        with mock.patch.object(real, "PERSON", 0.2):
            self.assertEqual(self.agent.use("use_terminal", window=4), real.TOLD["asking"])
        self.assertEqual(len(self.desktop.heard), 2)

    def test_a_question_that_the_desktop_has_not_confirmed_is_taken_back_too(self):
        self.desktop.plan = [YES, [], [refusal("asking"), OK]]
        number = self.agent.send("tools/call", name="use_terminal", arguments={"window": 4})
        self.desktop.wait_for(2)
        self.agent.write({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": number}})
        self.desktop.wait_for(3)
        self.assertEqual(self.desktop.heard[2], "End")

    def test_no_question_is_left_for_an_agent_that_gave_up(self):
        self.desktop.plan = [YES, [refusal("asking"), "asked"], [OK]]
        number = self.agent.send("tools/call", name="use_terminal", arguments={"window": 4})
        self.desktop.wait_for(2)
        self.agent.write({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": number}})
        self.desktop.wait_for(3)
        self.assertEqual(self.desktop.heard[2], "End")


class Permission(unittest.TestCase):
    """A yes to looking is not a yes to clicking."""

    def setUp(self):
        self.desktop, self.agent = double.start(self)

    def test_the_first_click_after_looking_is_a_new_question(self):
        self.desktop.plan = [YES, [WINDOWS], [OK, "ended gone"], YES, [OK], [WINDOWS]]
        self.agent.use("list_windows")
        self.assertEqual(self.agent.use("click", **AT), DONE)
        self.agent.use("list_windows")
        self.assertEqual(self.desktop.heard, [LOOKS, "Windows", "End", USES, CLICK, "Windows"])

    def test_only_looking_ends_the_clicks_and_not_the_looking(self):
        self.desktop.plan = [YES, [refusal("look_only")], [WINDOWS], [OK], YES, [WINDOWS]]
        for _ in range(2):
            self.assertEqual(self.agent.use("click", **AT), real.TOLD["look_only"])
        self.assertIn("windows", self.agent.use("list_windows"))
        self.assertEqual(self.agent.use("end_control"), {"ended": True})
        self.assertIn("windows", self.agent.use("list_windows"))
        self.assertEqual(self.agent.use("type_text", text="a"), f"0 of 1 letters arrived. {real.TOLD['look_only']}")
        self.assertEqual(self.desktop.heard, [USES, CLICK, "Windows", "End", LOOKS, "Windows"])

    def test_a_no_to_clicking_is_final_for_looking_too(self):
        self.desktop.plan = [YES, [WINDOWS], [OK, "ended gone"], [OK, "asked", "ended refused"]]
        self.agent.use("list_windows")
        for tool, given in (("click", AT), ("click", AT), ("list_windows", {})):
            with self.subTest(tool):
                self.assertEqual(self.agent.use(tool, **given), real.TOLD["refused"])
        self.assertEqual(len(self.desktop.heard), 4)

    def test_after_a_touch_only_a_new_picture_allows_a_click(self):
        self.desktop.plan = [YES, [OK, "paused", "working"], [WINDOWS], [refusal("no_window")], [self.desktop.save_picture(8)], [OK]]
        self.assertEqual(self.agent.use("click", **AT), DONE)
        self.assertEqual(self.agent.use("click", **AT), real.TOLD["touched"])
        self.agent.use("list_windows")
        self.assertEqual(self.agent.use("take_picture", window=99), "the reason")
        self.assertEqual(self.agent.use("click", **AT), real.TOLD["touched"])
        self.agent.use("take_picture")
        self.assertEqual(self.agent.use("click", **AT), DONE)

    def test_a_click_in_a_pause_is_not_tried_twice(self):
        self.desktop.plan = [YES, [refusal("paused"), "working"]]
        self.assertEqual(self.agent.use("click", **AT), real.TOLD["paused"])
        self.assertEqual(self.agent.use("click", **AT), real.TOLD["touched"])
        self.assertEqual(self.desktop.heard, [USES, CLICK])

    def test_what_is_typed_is_not_written_down(self):
        with mock.patch.object(tools, "result", side_effect=ZeroDivisionError("secret words")), mock.patch("sys.stderr") as told:
            self.desktop.plan = [YES, [OK]]
            self.assertIn("fault of its own", self.agent.use("type_text", text="secret words"))
        self.assertNotIn("secret", str(told.mock_calls))


if __name__ == "__main__":
    unittest.main()
