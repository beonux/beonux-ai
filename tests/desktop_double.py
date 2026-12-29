"""A desktop and a person for the tests of beonux-agent, and an agent that talks to it."""

from __future__ import annotations

import contextlib
import json
import os
import socket
import struct
import sys
import tempfile
import threading
import zlib
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "usr/lib/beonux-ai"))

from beonux_agent import picture  # noqa: E402
from beonux_agent.server import Server  # noqa: E402

KEY = "io.modelcontextprotocol/"
MODERN = {
    f"{KEY}protocolVersion": "2026-07-28",
    f"{KEY}clientInfo": {"name": "tester", "version": "1"},
    f"{KEY}clientCapabilities": {},
}


def drawn(width=3, height=2, form=(8, 6, 0, 0, 0), first=b"\0", body=None):
    """A picture as the desktop writes it, not packed, and its pixels."""
    pixels = bytes((37 * place) % 256 if place % 4 < 3 else 255 for place in range(4 * width * height))
    lines = b"".join(first + pixels[start : start + 4 * width] for start in range(0, len(pixels), 4 * width))
    head = struct.pack(">IIBBBBB", width, height, *form)
    body = zlib.compress(lines, 0) if body is None else body
    return picture.SIGNATURE + picture.chunk(b"IHDR", head) + picture.chunk(b"IDAT", body) + picture.chunk(b"IEND", b""), pixels


class Desktop:
    """It answers each request with the lines that the test wrote down for it, in order."""

    def __init__(self, folder: Path):
        self.folder, self.heard, self.plan, self.links = folder, [], [], []
        self.has_heard = threading.Condition()
        self.listener = socket.socket(socket.AF_UNIX)
        self.listener.bind(str(folder / "s"))
        self.listener.listen()
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        with contextlib.suppress(OSError):
            while True:
                link, _ = self.listener.accept()
                self.links.append(link)
                threading.Thread(target=self.follow, args=(link,), daemon=True).start()

    def follow(self, link):
        with contextlib.suppress(OSError):
            for line in link.makefile("rb"):
                lines = self.plan.pop(0) if self.plan else ()
                if lines is None:
                    # shutdown() reaches the other side at once, although makefile() still holds the socket.
                    link.shutdown(socket.SHUT_RDWR)
                    link.close()
                else:
                    self.say(*lines, link=link)
                with self.has_heard:
                    self.heard.append(json.loads(line)["BeonuxAgent"])
                    self.has_heard.notify_all()

    def say(self, *lines, link=None):
        """Send these lines. A text is news of that state, and "ended" comes with its reason."""
        for line in lines:
            if isinstance(line, str):
                state, _, why = line.partition(" ")
                line = {"BeonuxAgentState": {"state": state, **({"why": why} if why else {})}}
            (link or self.links[-1]).sendall(line if isinstance(line, bytes) else json.dumps(line).encode() + b"\n")

    def wait_for(self, count):
        """Wait until so many requests have come."""
        with self.has_heard:
            assert self.has_heard.wait_for(lambda: len(self.heard) >= count, 5), self.heard

    def save_picture(self, number=1, data=None):
        """Put a picture where the desktop puts it, and return the answer that names it."""
        place = self.folder / "beonux-agent"
        place.mkdir(exist_ok=True)
        path = place / f"{number}.png"
        path.write_bytes(drawn()[0] if data is None else data)
        return {"Ok": {"Picture": {"id": number, "path": str(path), "width": 3, "height": 2}}}

    def close(self):
        self.listener.close()
        for link in self.links:
            link.close()


OK = {"Ok": "Handled"}
YES = (OK, "asked", "working")


class Agent:
    """It writes requests to the server and reads the answers."""

    def __init__(self):
        there, self.pen = os.pipe()
        self.page, here = os.pipe()
        self.pen, self.page = open(self.pen, "wb"), open(self.page, "rb")
        self.source, self.sink = open(there, "rb"), open(here, "wb")
        self.server = Server(self.source, self.sink)
        self.thread = threading.Thread(target=self.server.serve, daemon=True)
        self.thread.start()
        self.count = 0

    def write(self, message):
        line = message if isinstance(message, bytes) else json.dumps(message).encode()
        self.pen.write(line + b"\n")
        self.pen.flush()

    def read(self):
        return json.loads(self.page.readline())

    def send(self, method, meta=MODERN, **values):
        """Send a request and return its number."""
        self.count += 1
        params = {**values, **({"_meta": meta} if meta else {})}
        self.write({"jsonrpc": "2.0", "id": self.count, "method": method, "params": params})
        return self.count

    def ask(self, method, meta=MODERN, **values):
        """Send a request and return its answer."""
        number = self.send(method, meta, **values)
        answer = self.read()
        assert answer["id"] == number, answer
        return answer

    def use(self, tool, **given):
        """Use a tool and return what it found, or the sentence that says why not."""
        found = self.ask("tools/call", name=tool, arguments=given)["result"]
        return found["content"][0]["text"] if found["isError"] else found["structuredContent"]

    def close(self):
        for file in (self.pen, self.page):
            with contextlib.suppress(OSError):
                file.close()
        self.thread.join(5)
        assert not self.thread.is_alive(), "the server must end with its agent"
        for file in (self.source, self.sink):
            with contextlib.suppress(OSError):
                file.close()


def start(test):
    """A desktop, a person and an agent for one test."""
    folder = tempfile.TemporaryDirectory()
    test.addCleanup(folder.cleanup)
    desktop = Desktop(Path(folder.name))
    test.addCleanup(desktop.close)
    here = {"NIRI_SOCKET": str(desktop.folder / "s"), "XDG_RUNTIME_DIR": folder.name}
    patch = mock.patch.dict(os.environ, here)
    patch.start()
    test.addCleanup(patch.stop)
    agent = Agent()
    test.addCleanup(agent.close)
    return desktop, agent
