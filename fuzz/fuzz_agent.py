"""Fuzz target for beonux-agent: what an agent sends, what the desktop sends, and its pictures. The tests replay its seeds."""

from __future__ import annotations

import io
import json
import os
import sys
from pathlib import Path

try:
    import atheris
except ImportError:
    atheris = None

# The fuzzing build puts the package beside this file.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "usr/lib/beonux-ai"))

from beonux_agent import desktop, picture
from beonux_agent.server import Server

os.environ.pop("NIRI_SOCKET", None)
SERVER = Server(io.BytesIO(), io.BytesIO())


def read_agent(data: bytes) -> None:
    """Whatever an agent sends, each answer is one line of JSON-RPC."""
    SERVER.source, SERVER.sink = io.BytesIO(data), io.BytesIO()
    while line := SERVER.source.readline(2**16 + 1):
        SERVER.receive(line)
    SERVER.jobs.put(None)
    SERVER.work()
    for line in SERVER.sink.getvalue().splitlines():
        answer = json.loads(line)
        if answer["jsonrpc"] != "2.0" or ("result" in answer) == ("error" in answer):
            raise ValueError(answer)


def read_desktop(data: bytes) -> None:
    """Whatever the desktop sends, it is news, an answer, or a trouble with a sentence."""
    SERVER.desktop.wanted = SERVER.desktop.back + 1
    for line in data.splitlines():
        SERVER.desktop.take(line)
        try:
            desktop.right_answer(SERVER.desktop.answer)
        except desktop.Trouble as trouble:
            if not isinstance(trouble.text, str) or not trouble.text:
                raise ValueError(line) from trouble
    # There is no connection, so what was said on it must not stay.
    SERVER.desktop.state = SERVER.desktop.final = ""


def read_picture(data: bytes) -> None:
    """A picture is whole or refused."""
    try:
        width, height, file = picture.packed(data)
    except picture.Damaged:
        return
    if not (width and height and file.startswith(picture.SIGNATURE)):
        raise ValueError((width, height))


def check(data: bytes) -> None:
    """The first letter says who sends the rest."""
    {b"a": read_agent, b"d": read_desktop}.get(data[:1], read_picture)(data[1:])


def main() -> None:
    """Run the fuzzer."""
    atheris.instrument_all()
    atheris.Setup(sys.argv, check)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
