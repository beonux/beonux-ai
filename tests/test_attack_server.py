"""What an agent can do that it should not."""

import time
import unittest

import desktop_double as double
from beonux_agent import desktop as real
from desktop_double import OK, YES

AT = {"picture": 1, "x": 1, "y": 1}
ASKING = {"Err": "asking: the reason"}


class ServerAttacks(unittest.TestCase):
    """An agent and its desktop."""

    def setUp(self):
        self.desktop, self.agent = double.start(self)

    def test_a_yes_to_a_terminal_is_no_new_picture(self):
        """The person touched something, and the agent has not looked since."""
        self.desktop.plan = [YES, [OK, "paused", "working"], [ASKING, "asked", "working"], [OK], [OK]]
        self.agent.use("click", **AT)
        self.assertEqual(self.agent.use("click", **AT), real.TOLD["touched"])
        self.agent.use("use_terminal", window=4)
        self.assertEqual(self.agent.use("click", **AT), real.TOLD["touched"])

    def test_the_permission_ends_when_nobody_reads_the_answers(self):
        self.desktop.plan = [YES, [OK], [OK]]
        self.agent.use("click", **AT)
        self.agent.page.close()
        self.agent.send("tools/call", name="click", arguments=AT)
        time.sleep(1)
        self.assertIsNone(self.agent.server.desktop.link)

    def test_no_name_of_a_tool_ends_the_server(self):
        for depth in (100, 300, 500, 700, 900, 950, 980, 990, 1000, 2000, 5000, 9000, 20000):
            line = '{"jsonrpc":"2.0","id":1,"method":"initialize"}\n'
            self.agent.write(line.strip().encode())
            self.agent.read()
            name = "[" * depth + "]" * depth
            self.agent.write(f'{{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{{"name":{name}}}}}'.encode())
            with self.subTest(depth):
                time.sleep(0.05)
                self.assertTrue(self.agent.thread.is_alive())
                self.assertIn("error", self.agent.read())


if __name__ == "__main__":
    unittest.main()
