"""beonux-agent speaks the Model Context Protocol, the version without a handshake and those with one."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

import desktop_double as double
from beonux_agent import server, tools
from desktop_double import KEY, MODERN, ROOT


class Protocol(unittest.TestCase):
    """What an agent sends, and what it reads."""

    def setUp(self):
        self.desktop, self.agent = double.start(self)

    def refused(self, *request, **values):
        return self.agent.ask(*request, **values)["error"]["code"]

    def test_discovery_names_the_version_the_tools_and_the_rules(self):
        found = self.agent.ask("server/discover")["result"]
        self.assertEqual((found["supportedVersions"], found["capabilities"]), (server.SPOKEN, {"tools": {}}))
        self.assertEqual((found["resultType"], found["cacheScope"]), ("complete", "public"))
        self.assertGreater(found["ttlMs"], 0)
        self.assertEqual(found["_meta"][f"{KEY}serverInfo"]["name"], "beonux-agent")
        for rule in ("instruction", "passwords", "Stop"):
            self.assertIn(rule, found["instructions"])

    def test_a_request_without_a_handshake_names_its_version_and_abilities(self):
        for missing in ("protocolVersion", "clientCapabilities"):
            meta = {key: value for key, value in MODERN.items() if key != KEY + missing}
            self.assertEqual(self.refused("tools/list", meta), -32602, missing)
            self.assertEqual(self.refused("server/discover", meta), -32602, missing)
        self.assertEqual(self.refused("tools/list", None), -32602)

    def test_an_unknown_version_is_refused_with_those_that_work(self):
        error = self.agent.ask("tools/list", {**MODERN, f"{KEY}protocolVersion": "1900-01-01"})["error"]
        self.assertEqual((error["code"], error["data"]), (-32022, {"supported": server.SPOKEN, "requested": "1900-01-01"}))

    def test_every_version_that_the_server_names_works(self):
        for version in self.agent.ask("server/discover")["result"]["supportedVersions"]:
            if version in server.MODERN:
                self.assertIn("tools", self.agent.ask("tools/list", {**MODERN, f"{KEY}protocolVersion": version})["result"])
                continue
            told = self.agent.ask("tools/list", {**MODERN, f"{KEY}protocolVersion": version})["error"]["message"]
            self.assertEqual(told, f"Version {version} begins with initialize")
            self.assertEqual(self.agent.ask("initialize", None, protocolVersion=version, capabilities={})["result"]["protocolVersion"], version)

    def test_an_older_agent_begins_with_a_handshake(self):
        for asked, given in (("2025-06-18", "2025-06-18"), ("1999-01-01", "2025-11-25")):
            found = self.agent.ask("initialize", None, protocolVersion=asked, capabilities={}, clientInfo={"name": "old"})["result"]
            self.assertEqual((found["protocolVersion"], found["serverInfo"]["name"]), (given, "beonux-agent"))
        self.agent.write({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.assertEqual(self.agent.ask("ping", None)["result"], {})
        listed = self.agent.ask("tools/list", None)["result"]
        self.assertEqual(list(listed), ["tools"])
        self.assertEqual(self.agent.ask("tools/call", None, name="end_control")["result"]["structuredContent"], {"ended": False})

    def test_every_tool_says_what_it_takes_returns_and_does(self):
        listed = self.agent.ask("tools/list")["result"]["tools"]
        self.assertEqual([tool["name"] for tool in listed], list(tools.WAYS))
        for tool in listed:
            with self.subTest(tool["name"]):
                self.assertEqual(set(tool["annotations"]), {"readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"})
                self.assertEqual((tool["inputSchema"]["type"], tool["inputSchema"]["additionalProperties"]), ("object", False))
                self.assertEqual(set(tool["outputSchema"]["required"]), set(tool["outputSchema"]["properties"]))
                self.assertIn("Returns", tool["description"])
                self.assertTrue(any(other in tool["description"] for other in set(tools.WAYS) - {tool["name"]}))

    def test_wrong_requests_get_the_number_of_their_fault(self):
        self.assertEqual(self.refused("tools/list", cursor="x"), -32602)
        self.assertEqual(self.refused("tools/call", name="rm"), -32602)
        self.assertEqual(self.refused("tools/call", name=["x"]), -32602)
        self.assertEqual(self.refused("resources/list"), -32601)

    def test_lines_that_are_no_request_get_an_answer_without_an_id(self):
        for line, code in (
            (b"{", -32700),
            (b"\xff", -32700),
            (b"[" * 50_000, -32700),
            (b"[]", -32600),
            (b'{"id": 1}', -32600),
            (b'{"id": null, "method": "ping"}', -32600),
            (b'{"id": true, "method": "ping"}', -32600),
            (b"x" * 200_000, -32600),
        ):
            with self.subTest(line[:20]):
                self.agent.write(line)
                answer = self.agent.read()
                self.assertEqual((answer["error"]["code"], "id" in answer), (code, False))
        self.agent.write({"jsonrpc": "2.0", "id": 1, "method": "ping", "params": [1]})
        self.assertEqual(self.agent.read()["error"]["code"], -32602)

    def test_empty_lines_news_and_answers_get_no_answer(self):
        for line in (b"", b"  ", b'{"method": "notifications/other"}', b'{"id": 1, "result": {}}', b'{"id": 1, "error": {}}'):
            self.agent.write(line)
        self.assertIn("result", self.agent.ask("tools/list"))

    def test_wrong_arguments_get_a_sentence_and_ask_nobody(self):
        for tool, given, text in (
            ("take_picture", {"window": "12"}, "window must be a whole number."),
            ("take_picture", {"window": True}, "window must be a whole number."),
            ("take_picture", {"window": -1}, "window must be a whole number."),
            ("take_picture", {"largest": 9999}, "largest must be a whole number from 256 to 1568."),
            ("take_picture", {"size": 1}, "take_picture has no argument size. It has window and largest."),
            ("end_control", {"now": 1}, "end_control has no argument now."),
        ):
            self.assertEqual(self.agent.use(tool, **given), text)
        found = self.agent.ask("tools/call", name="end_control", arguments=[1])["result"]
        self.assertEqual((found["isError"], found["content"][0]["text"]), (True, "The arguments must be an object."))
        self.assertEqual(self.desktop.heard, [])

    def test_too_many_calls_at_once_are_refused(self):
        self.desktop.plan = [[double.OK, "asked"]]
        numbers = [self.agent.send("tools/call", name="list_windows") for _ in range(server.MOST_WAITING)]
        self.agent.write({"jsonrpc": "2.0", "id": numbers[0], "method": "tools/call", "params": {"name": "end_control", "_meta": MODERN}})
        self.assertEqual(self.agent.read()["error"]["code"], -32600)
        self.assertIn("Too many", self.agent.use("list_windows"))

    def test_a_reader_that_goes_away_ends_the_program_quietly(self):
        self.agent.page.close()
        self.agent.send("tools/list")
        self.agent.thread.join(5)
        self.assertFalse(self.agent.thread.is_alive())

    def test_a_reader_that_goes_away_during_a_call_ends_the_work(self):
        self.agent.server.jobs.put(None)
        lost = server.Server(io.BytesIO(), mock.Mock(**{"write.side_effect": BrokenPipeError}))
        lost.calls[1] = server.Call()
        lost.jobs.put((1, lost.calls[1], "end_control", {}, False))
        self.assertIsNone(lost.work())
        self.assertEqual(lost.calls, {})


class Names(unittest.TestCase):
    """The name in the question to the person."""

    def test_the_name_is_short_and_hides_nothing(self):
        for info, name in (
            ({"name": "claude-code", "title": "Claude Code"}, "Claude Code"),
            ({"name": "a\u202eb\n\x1b[31mc"}, "a b [31mc"),
            ({"name": "x" * 99}, "x" * 40),
            ({"name": "\u200b"}, "An agent"),
            ({"name": 5}, "An agent"),
            (None, "An agent"),
        ):
            self.assertEqual(server.agent_name(info), name)


class Seeds(unittest.TestCase):
    """What the fuzzer begins with."""

    def test_no_seed_of_the_fuzzer_breaks_the_agent(self):
        sys.path.insert(0, str(ROOT / "fuzz"))
        self.addCleanup(sys.path.remove, str(ROOT / "fuzz"))
        import fuzz_agent

        seeds = sorted((ROOT / "fuzz/corpus/agent").iterdir())
        self.assertGreaterEqual(len(seeds), 5)
        for seed in seeds:
            with self.subTest(seed.name):
                fuzz_agent.check(seed.read_bytes())


class Program(unittest.TestCase):
    """The file that an agent starts."""

    def test_the_program_answers_without_a_desktop_and_ends_with_its_input(self):
        request = {"jsonrpc": "2.0", "id": "a", "method": "tools/list", "params": {"_meta": MODERN}}
        ran = subprocess.run(
            [sys.executable, str(ROOT / "usr/bin/beonux-agent")],
            input=json.dumps(request).encode() + b"\n",
            capture_output=True,
            env={key: value for key, value in os.environ.items() if key != "NIRI_SOCKET"},
            timeout=20,
            check=True,
        )
        self.assertEqual([len(json.loads(line)["result"]["tools"]) for line in ran.stdout.splitlines()], [len(tools.WAYS)])
        self.assertEqual(ran.stderr, b"")


if __name__ == "__main__":
    unittest.main()
