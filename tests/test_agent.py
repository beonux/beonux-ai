"""beonux-agent shows the screen only with the person's yes, and says in a sentence why it does not."""

from __future__ import annotations

import base64
import os
import threading
import unittest
import zlib
from unittest import mock

import desktop_double as double
from beonux_agent import desktop as real
from beonux_agent import picture, tools
from desktop_double import OK, YES, drawn

ASK = {"Ask": {"name": "tester", "use": False}}
SEE = {"See": {"window": None, "largest": 1568}}
WINDOWS = {"Ok": {"Windows": [{"id": 12, "app_id": "org.beonux.Settings", "title": "System\u202eSettings\n"}]}}


def pixels_of(file):
    """The pixels of a packed picture, read as every program reads a PNG file."""
    head, lines = picture.parts(file)
    width = int.from_bytes(head[:4], "big") * 3
    body, above, found = zlib.decompress(lines), bytes(width), b""
    for start in range(0, len(body), width + 1):
        assert body[start] == 2
        above = bytes((new + old) % 256 for new, old in zip(body[start + 1 : start + 1 + width], above))
        found += above
    return found


class Looking(unittest.TestCase):
    """What the person's answer changes."""

    def setUp(self):
        self.desktop, self.agent = double.start(self)

    def test_nothing_is_asked_before_an_agent_looks(self):
        self.agent.ask("tools/list")
        self.assertEqual((self.desktop.heard, self.desktop.links), ([], []))

    def test_a_yes_shows_the_same_picture_smaller_and_leaves_no_file(self):
        data, pixels = drawn(40, 30)
        self.desktop.plan = [YES, [self.desktop.save_picture(3, data)]]
        found = self.agent.ask("tools/call", name="take_picture")["result"]
        self.assertEqual(found["structuredContent"], {"picture": 3, "width": 40, "height": 30})
        self.assertEqual(found["content"][1]["mimeType"], "image/png")
        file = base64.b64decode(found["content"][1]["data"])
        self.assertEqual(pixels_of(file), bytes(byte for place, byte in enumerate(pixels) if place % 4 < 3))
        self.assertLess(len(file), len(data))
        self.assertEqual(list((self.desktop.folder / "beonux-agent").iterdir()), [])
        self.assertEqual(self.desktop.heard, [ASK, SEE])

    def test_one_yes_is_enough_until_the_agent_gives_it_back(self):
        self.desktop.plan = [YES, [WINDOWS], [WINDOWS], [OK], YES, [WINDOWS]]
        listed = {"windows": [{"id": 12, "app_id": "org.beonux.Settings", "title": "System Settings"}]}
        self.assertEqual([self.agent.use("list_windows") for _ in range(2)], [listed, listed])
        self.assertEqual(self.agent.use("end_control"), {"ended": True})
        self.assertEqual(self.agent.use("end_control"), {"ended": False})
        self.assertEqual(self.agent.use("list_windows"), listed)
        self.assertEqual(self.desktop.heard, [ASK, "Windows", "Windows", "End", ASK, "Windows"])

    def test_a_no_is_final(self):
        self.desktop.plan = [[OK, "asked", "ended refused"]]
        for _ in range(2):
            self.assertEqual(self.agent.use("take_picture"), real.TOLD["refused"])
        self.assertEqual(self.desktop.heard, [ASK])

    def test_stop_is_final_even_between_two_calls(self):
        self.desktop.plan = [YES, [WINDOWS, "ended stopped"]]
        self.agent.use("list_windows")
        for _ in range(2):
            self.assertEqual(self.agent.use("list_windows"), real.TOLD["stopped"])
        self.assertEqual(len(self.desktop.heard), 2)

    def test_stop_in_the_answer_is_final_too(self):
        self.desktop.plan = [YES, [{"Err": "stopped: x"}]]
        for _ in range(2):
            self.assertEqual(self.agent.use("list_windows"), real.TOLD["stopped"])
        self.assertEqual(len(self.desktop.heard), 2)

    def test_a_locked_screen_may_be_asked_for_again(self):
        self.desktop.plan = [[OK, "ended locked"], YES, [WINDOWS]]
        self.assertEqual(self.agent.use("list_windows"), real.TOLD["locked"])
        self.assertIn("windows", self.agent.use("list_windows"))

    def test_a_person_without_an_answer_is_asked_only_once(self):
        self.desktop.plan = [[OK, "asked"], [WINDOWS]]
        with mock.patch.object(real, "PERSON", 0.05):
            self.assertEqual(self.agent.use("list_windows"), real.TOLD["asking"])
            self.assertEqual(self.agent.use("list_windows"), real.TOLD["asking"])
        self.desktop.say("working")
        self.assertIn("windows", self.agent.use("list_windows"))
        self.assertEqual(self.desktop.heard, [ASK, "Windows"])

    def test_looking_goes_on_after_a_pause(self):
        self.desktop.plan = [YES, [{"Err": "paused: x"}, "paused", "working"], [WINDOWS]]
        self.assertIn("windows", self.agent.use("list_windows"))
        self.assertEqual(self.desktop.heard, [ASK, "Windows", "Windows"])

    def test_a_long_pause_ends_the_call_and_not_the_permission(self):
        self.desktop.plan = [YES, [WINDOWS, "paused"], [WINDOWS]]
        self.agent.use("list_windows")
        with mock.patch.object(real, "PAUSE", 0.05):
            self.assertEqual(self.agent.use("list_windows"), real.TOLD["paused"])
        self.desktop.say("working")
        self.assertIn("windows", self.agent.use("list_windows"))

    def test_a_lost_permission_is_asked_for_once_more(self):
        self.desktop.plan = [YES, [{"Err": "not_granted: x"}], YES, [{"Err": "not_granted: The person must say yes."}]]
        self.assertEqual(self.agent.use("list_windows"), "The person must say yes.")
        self.assertEqual(self.desktop.heard, [ASK, "Windows", ASK, "Windows"])

    def test_agents_that_are_turned_off_learn_where_to_turn_them_on(self):
        self.desktop.plan = [[{"Err": "off: x"}]]
        self.assertIn("System Settings", self.agent.use("take_picture"))

    def test_the_desktop_explains_what_only_it_knows(self):
        self.desktop.plan = [YES, [{"Err": "no_window: There is no window 99."}]]
        self.assertEqual(self.agent.use("take_picture", window=99, largest=800), "There is no window 99.")
        self.assertEqual(self.desktop.heard[1], {"See": {"window": 99, "largest": 800}})


class Cancelling(unittest.TestCase):
    """The agent does not wait any more."""

    def setUp(self):
        self.desktop, self.agent = double.start(self)

    def cancel(self, number):
        self.agent.write({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": number}})

    def test_a_cancelled_question_leaves_the_screen_without_an_answer(self):
        self.desktop.plan = [[OK, "asked"], [OK], YES, [WINDOWS]]
        first = self.agent.send("tools/call", name="list_windows")
        self.desktop.wait_for(1)
        waiting = self.agent.send("tools/call", name="list_windows")
        self.cancel(waiting)
        self.cancel(first)
        self.desktop.wait_for(2)
        self.assertIn("windows", self.agent.use("list_windows"))
        self.assertEqual(self.desktop.heard, [ASK, "End", ASK, "Windows"])

    def test_a_question_cancelled_before_the_desktop_shows_it_is_taken_back(self):
        # The desktop has the question and has not answered yet. Its answer comes with the one to "End".
        self.desktop.plan = [[], [OK, "asked", OK], YES, [WINDOWS]]
        early = self.agent.send("tools/call", name="list_windows")
        self.desktop.wait_for(1)
        self.cancel(early)
        self.desktop.wait_for(2)
        self.assertIn("windows", self.agent.use("list_windows"))
        self.assertEqual(self.desktop.heard, [ASK, "End", ASK, "Windows"])

    def test_a_desktop_that_goes_while_a_question_is_taken_back_is_found_again(self):
        self.desktop.plan = [[], None, YES, [WINDOWS]]
        early = self.agent.send("tools/call", name="list_windows")
        self.desktop.wait_for(1)
        self.cancel(early)
        self.desktop.wait_for(2)
        self.assertIn("windows", self.agent.use("list_windows"))

    def test_a_picture_that_comes_too_late_is_deleted(self):
        late = self.desktop.save_picture(1)
        self.desktop.plan = [YES, [], [late, WINDOWS]]
        number = self.agent.send("tools/call", name="take_picture")
        self.desktop.wait_for(2)
        self.cancel(number)
        self.assertIn("windows", self.agent.use("list_windows"))
        self.assertEqual(list((self.desktop.folder / "beonux-agent").iterdir()), [])

    def test_a_late_answer_without_a_picture_is_left_alone(self):
        self.desktop.plan = [YES, [], [WINDOWS, WINDOWS]]
        number = self.agent.send("tools/call", name="list_windows")
        self.desktop.wait_for(2)
        self.cancel(number)
        self.assertIn("windows", self.agent.use("list_windows"))

    def test_a_bell_that_nobody_hears_blocks_nobody(self):
        desk = real.Desktop()
        ringing = threading.Thread(target=lambda: [desk.ring() for _ in range(70_000)], daemon=True)
        ringing.start()
        ringing.join(10)
        self.assertFalse(ringing.is_alive())

    def test_cancelling_what_is_not_there_changes_nothing(self):
        for number in (77, None, [1], {"a": 1}):
            self.cancel(number)
        self.agent.write({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": [1]})
        self.assertIn("result", self.agent.ask("tools/list"))


class Faults(unittest.TestCase):
    """A desktop that is not there, goes away or talks nonsense."""

    def setUp(self):
        self.desktop, self.agent = double.start(self)

    def test_without_a_desktop_only_the_tools_fail(self):
        with mock.patch.dict(os.environ, NIRI_SOCKET=""):
            self.assertEqual(self.agent.use("list_windows"), real.TOLD["none"])
        self.assertIn("result", self.agent.ask("tools/list"))

    def test_a_desktop_that_goes_away_is_found_again(self):
        self.desktop.plan = [YES, None, YES, [WINDOWS]]
        self.assertEqual(self.agent.use("list_windows"), real.TOLD["gone"])
        self.assertIn("windows", self.agent.use("list_windows"))
        self.assertEqual(self.desktop.heard, [ASK, "Windows", ASK, "Windows"])

    def test_a_desktop_that_went_between_two_calls_is_found_again(self):
        self.desktop.plan = [YES, [WINDOWS], YES, [WINDOWS]]
        self.agent.use("list_windows")
        self.desktop.links[0].shutdown(2)
        self.assertIn("windows", self.agent.use("list_windows"))
        self.assertEqual(len(self.desktop.links), 2)

    def test_a_broken_way_to_the_desktop_ends_the_connection(self):
        desk = real.Desktop()
        for method in ("sendall", "recv"):
            desk.connect()
            desk.link.close()  # The real one, before its double takes its place.
            desk.link = mock.Mock(**{f"{method}.side_effect": OSError})
            with self.subTest(method), self.assertRaisesRegex(real.Trouble, "gone"):
                desk.send("End") if method == "sendall" else desk.read()
            self.assertIsNone(desk.link)

    def test_a_silent_desktop_is_not_waited_for_without_end(self):
        with mock.patch.object(real, "SOON", 0.05):
            self.assertEqual(self.agent.use("list_windows"), real.TOLD["silent"])

    def test_a_line_without_end_ends_the_connection(self):
        self.desktop.plan = [[b"x" * (real.LONGEST_LINE + 1)]]
        self.assertEqual(self.agent.use("list_windows"), real.TOLD["gone"])

    def test_nonsense_from_the_desktop_becomes_a_sentence(self):
        wrong = (b"no json\n", b"[" * 100_000 + b"\n", [1], {"Err": 5}, {"Ok": "Handled"}, {"Ok": {"Windows": [{"id": "x"}]}})
        self.desktop.plan = [YES, *([line] for line in wrong)]
        for line in wrong:
            with self.subTest(line=line[:20] if isinstance(line, bytes) else line):
                self.assertEqual(self.agent.use("list_windows"), real.TOLD["strange"])

    def test_a_picture_without_a_path_becomes_a_sentence(self):
        self.desktop.plan = [YES, [{"Ok": {"Picture": {"id": 1}}}]]
        self.assertEqual(self.agent.use("take_picture"), real.TOLD["strange"])

    def test_a_picture_from_another_folder_is_neither_read_nor_deleted(self):
        secret = self.desktop.folder / "secret.png"
        secret.write_bytes(b"mine")
        paths = (str(secret), f"{self.desktop.folder}/beonux-agent/../secret.png", f"{self.desktop.folder}/beonux-agent/x.txt")
        self.desktop.plan = [YES, *([{"Ok": {"Picture": {"id": 1, "path": path}}}] for path in paths)]
        for path in paths:
            with self.subTest(path):
                self.assertIn("another folder", self.agent.use("take_picture"))
        self.assertEqual(secret.read_bytes(), b"mine")

    def test_a_fault_of_our_own_ends_one_call_only(self):
        def fail(*_):
            raise ZeroDivisionError

        with mock.patch.dict(tools.WAYS, end_control=fail), mock.patch("sys.stderr"):
            self.assertIn("fault of its own", self.agent.use("end_control"))
        self.assertEqual(self.agent.use("end_control"), {"ended": False})


class Pictures(unittest.TestCase):
    """Only a picture of the desktop's own form is taken."""

    def setUp(self):
        self.desktop, _ = double.start(self)
        self.path = self.desktop.save_picture()["Ok"]["Picture"]["path"]

    def test_files_of_another_form_are_refused(self):
        good = drawn()[0]
        wrong = {
            "not a PNG file": b"GIF89a",
            "no head": picture.SIGNATURE,
            "form is unknown": drawn(form=(8, 2, 0, 0, 0))[0],
            "another form": drawn(first=b"\1")[0],
            "cannot be unpacked": drawn(body=b"nonsense")[0],
        }
        for text, data in wrong.items():
            with self.subTest(text), self.assertRaisesRegex(picture.Damaged, text):
                picture.packed(data)
        for data in (drawn(body=zlib.compress(b"\0" * 5))[0], drawn(body=zlib.compress(b"\0" * 10**6))[0]):
            with self.assertRaisesRegex(picture.Damaged, "another form"):
                picture.packed(data)
        for width, height in ((0, 2), (picture.LONGEST + 1, 1)):
            head = picture.chunk(b"IHDR", picture.struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            with self.assertRaisesRegex(picture.Damaged, "unknown"):
                picture.packed(picture.SIGNATURE + head)
        self.assertEqual(picture.packed(good)[:2], (3, 2))

    def test_a_link_and_a_folder_are_not_pictures(self):
        secret = self.desktop.folder / "secret"
        secret.write_bytes(drawn()[0])
        os.unlink(self.path)
        os.symlink(secret, self.path)
        with self.assertRaisesRegex(picture.Damaged, "cannot be read"):
            picture.taken(self.path)
        self.assertFalse(os.path.lexists(self.path))
        self.assertTrue(secret.exists())
        os.mkfifo(self.path)
        with self.assertRaisesRegex(picture.Damaged, "not a file"):
            picture.taken(self.path)

    def test_a_file_that_is_too_large_is_refused(self):
        with mock.patch.object(picture, "BIGGEST", 10), self.assertRaisesRegex(picture.Damaged, "too large"):
            picture.taken(self.path)

    def test_forgetting_twice_is_no_fault(self):
        picture.forget(self.path)
        picture.forget(self.path)
        self.assertFalse(os.path.exists(self.path))

    def test_the_difference_is_right_for_every_pair_of_bytes(self):
        these, those = bytes(range(256)) * 256, bytes(byte for byte in range(256) for _ in range(256))
        self.assertEqual(picture.difference(these, those), bytes((new - old) % 256 for new, old in zip(these, those)))
