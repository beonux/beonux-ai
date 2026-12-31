"""The Model Context Protocol over standard input and output, one message on each line.

It speaks the version without a handshake (2026-07-28) and those with one, to each agent as it begins.
"""

from __future__ import annotations

import argparse
import json
import queue
import sys
import threading
from typing import BinaryIO

from beonux_agent import VERSION, tools
from beonux_agent.desktop import Call, Cancelled, Desktop

MODERN = ["2026-07-28"]
LEGACY = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]
# What an agent is told: a server that speaks both kinds names both.
SPOKEN = MODERN + LEGACY
KEY = "io.modelcontextprotocol/"
# The numbers that the protocol gives to faults.
UNREADABLE, NO_REQUEST, NO_METHOD, WRONG_VALUES, OTHER_VERSION = -32700, -32600, -32601, -32602, -32022
# No request of an agent is longer, and so many may wait. Only one is worked on at a time.
LONGEST, MOST_WAITING = 2**16, 8
# The tools change only with a new version of this program.
AN_HOUR = 3_600_000
ME = {"name": "beonux-agent", "title": "Beonux screen for agents", "version": VERSION}


class Fault(Exception):
    """A request that cannot be answered."""

    def __init__(self, code: int, text: str, data: object = None):
        super().__init__(text)
        self.error = {"code": code, "message": text, **({"data": data} if data else {})}


class Server:
    """One agent at the other end."""

    def __init__(self, source: BinaryIO, sink: BinaryIO):
        self.source, self.sink, self.lock = source, sink, threading.Lock()
        self.desktop = Desktop()
        self.agent = ""
        self.has_shaken_hands = False
        self.calls: dict[int | str, Call] = {}
        self.jobs: queue.SimpleQueue = queue.SimpleQueue()

    def serve(self) -> None:
        """Answer until the agent closes its end."""
        worker = threading.Thread(target=self.work, daemon=True)
        worker.start()
        try:
            while line := self.source.readline(LONGEST + 1):
                self.receive(line)
        except BrokenPipeError:
            pass  # Nobody reads the answers any more.
        for call in list(self.calls.values()):
            call.is_cancelled = True
        self.jobs.put(None)
        self.desktop.ring()
        worker.join(2)
        self.desktop.disconnect()

    def send(self, message: dict) -> None:
        """Write one message as one line."""
        with self.lock:
            self.sink.write(json.dumps({"jsonrpc": "2.0", **message}, ensure_ascii=False).encode("utf-8", "replace") + b"\n")
            self.sink.flush()

    def receive(self, line: bytes) -> None:
        """Read one line, and answer it if it is a request."""
        if len(line) > LONGEST:
            while line and not line.endswith(b"\n"):
                line = self.source.readline(LONGEST)
            self.send({"error": Fault(NO_REQUEST, f"A message has at most {LONGEST} bytes").error})
            return
        if not line.strip():
            return
        try:
            message = json.loads(line)
        except (ValueError, RecursionError):
            self.send({"error": Fault(UNREADABLE, "This is not JSON").error})
            return
        self.sort(message)

    def sort(self, message: object) -> None:
        """Tell requests from news and from what is neither."""
        if isinstance(message, dict) and "method" not in message and ("result" in message or "error" in message):
            return  # An answer, though nothing was asked.
        if not isinstance(message, dict) or not isinstance(message.get("method"), str):
            self.send({"error": Fault(NO_REQUEST, "This is not a request").error})
            return
        values = message.get("params") or {}
        if "id" not in message:
            if message["method"] == "notifications/cancelled" and isinstance(values, dict):
                self.cancel(values.get("requestId"))
            return
        number = message["id"]
        if type(number) not in (int, str):
            self.send({"error": Fault(NO_REQUEST, "The id must be a text or a whole number").error})
            return
        try:
            if not isinstance(values, dict):
                raise Fault(WRONG_VALUES, "params must be an object")
            answer = self.answer(number, message["method"], values)
        except Fault as fault:
            self.send({"id": number, "error": fault.error})
            return
        if answer is not None:
            self.send({"id": number, "result": answer})

    def cancel(self, number: object) -> None:
        """The agent does not wait for this request any more."""
        call = self.calls.get(number) if type(number) in (int, str) else None
        if call:
            call.is_cancelled = True
            self.desktop.ring()

    def answer(self, number: int | str, method: str, values: dict) -> dict | None:
        """The result of a request, or nothing when a tool works on it."""
        meta = values.get("_meta") if isinstance(values.get("_meta"), dict) else {}
        if method == "server/discover" or f"{KEY}protocolVersion" in meta:
            must_be_modern(meta)
            name = agent_name(meta.get(f"{KEY}clientInfo"))
            return self.modern(number, method, values, name)
        if method == "initialize":
            return self.shake_hands(values)
        if method == "ping":
            return {}
        if not self.has_shaken_hands:
            raise Fault(WRONG_VALUES, f"Send _meta with {KEY}protocolVersion, or initialize first")
        return self.common(number, method, values, self.agent)

    def shake_hands(self, values: dict) -> dict:
        """Begin with an agent that speaks a version with a handshake."""
        self.agent, self.has_shaken_hands = agent_name(values.get("clientInfo")), True
        version = values.get("protocolVersion")
        return {
            "protocolVersion": version if version in LEGACY else LEGACY[0],
            "capabilities": {"tools": {}},
            "serverInfo": ME,
            "instructions": tools.INSTRUCTIONS,
        }

    def modern(self, number: int | str, method: str, values: dict, name: str) -> dict | None:
        """Answer in the version without a handshake, where each answer says who gives it."""
        if method == "server/discover":
            found = {"supportedVersions": SPOKEN, "capabilities": {"tools": {}}, "instructions": tools.INSTRUCTIONS}
        else:
            found = self.common(number, method, values, name, True)
        if found is not None:
            found = {**complete(found), "ttlMs": AN_HOUR, "cacheScope": "public"}
        return found

    def common(self, number: int | str, method: str, values: dict, name: str, is_modern: bool = False) -> dict | None:
        """What every version can ask for."""
        if method == "tools/list":
            if values.get("cursor") is not None:
                raise Fault(WRONG_VALUES, "There is only one page of tools")
            return {"tools": tools.TOOLS}
        if method != "tools/call":
            raise Fault(NO_METHOD, f"There is no method {tools.plain(method)}")
        tool = values.get("name")
        if not isinstance(tool, str) or tool not in tools.WAYS:
            raise Fault(WRONG_VALUES, f"There is no tool {tools.plain(tool)}")
        if number in self.calls:
            raise Fault(NO_REQUEST, "A request with this id is still open")
        call = Call(name)
        if len(self.calls) >= MOST_WAITING:
            found = tools.failure("Too many calls at once. Wait for the answers.")
            return self.send({"id": number, "result": complete(found) if is_modern else found})
        self.calls[number] = call
        self.jobs.put((number, call, tool, values.get("arguments") or {}, is_modern))
        return None

    def work(self) -> None:
        """Use the tools, one call after the other."""
        while job := self.jobs.get():
            number, call, tool, given, is_modern = job
            try:
                found = self.try_tool(call, tool, given)
            finally:
                del self.calls[number]
            if found and not call.is_cancelled:
                try:
                    self.send({"id": number, "result": complete(found) if is_modern else found})
                except BrokenPipeError:
                    self.desktop.disconnect()  # Nobody is there any more, so the permission ends.
                    return

    def try_tool(self, call: Call, tool: str, given: object) -> dict | None:
        """The result of a tool, or nothing when nobody waits for it."""
        if call.is_cancelled:
            return None
        try:
            return tools.use(self.desktop, call, tool, given)
        except Cancelled:
            return None
        except Exception as fault:  # One call may fail, the program must not.
            print(f"beonux-agent: {tool}: {type(fault).__name__}", file=sys.stderr)
            return tools.failure("beonux-agent has a fault of its own. The other tools may still work.")


def must_be_modern(meta: dict) -> None:
    """Refuse a request that does not say what the version without a handshake needs."""
    version, abilities = meta.get(f"{KEY}protocolVersion"), meta.get(f"{KEY}clientCapabilities")
    if not isinstance(version, str) or not isinstance(abilities, dict):
        raise Fault(WRONG_VALUES, f"_meta needs {KEY}protocolVersion and {KEY}clientCapabilities")
    if version not in MODERN:
        text = f"Version {version} begins with initialize" if version in LEGACY else "Unsupported protocol version"
        raise Fault(OTHER_VERSION, text, {"supported": SPOKEN, "requested": version})


def complete(found: dict) -> dict:
    """An answer of the version without a handshake."""
    return {"resultType": "complete", **found, "_meta": {f"{KEY}serverInfo": ME}}


def agent_name(info: object) -> str:
    """The name that the person reads in the question. The agent gives it itself, so it proves nothing."""
    name = (info.get("title") or info.get("name")) if isinstance(info, dict) else None
    return tools.plain(name, 40) if isinstance(name, str) and tools.plain(name) else "An agent"


def command_line() -> argparse.ArgumentParser:
    """It has no option of its own: everything else comes from the agent that starts it."""
    parser = argparse.ArgumentParser(prog="beonux-agent", description="Beonux: lets an agent that you start see and use your screen when you allow it")
    parser.add_argument("--version", action="version", version=f"beonux-agent {VERSION}", help="show the version")
    return parser


def main() -> None:
    """Serve the agent that started this program."""
    command_line().parse_args()
    Server(sys.stdin.buffer, sys.stdout.buffer).serve()
