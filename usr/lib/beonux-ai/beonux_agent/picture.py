"""The desktop writes a picture into a file. This reads it, deletes it and packs it for the way to a model."""

from __future__ import annotations

import os
import stat
import struct
import zlib
from pathlib import Path

SIGNATURE = b"\x89PNG\r\n\x1a\n"
# No side is longer than this, and no file holds more than such a picture needs.
LONGEST = 4096
BIGGEST = 4 * LONGEST * LONGEST + 2**20
# A PNG file says with this number that each line is written as its difference to the line above.
UP = b"\x02"


class Damaged(Exception):
    """This is not a picture as the desktop writes it."""


def folder() -> Path:
    """The only place that pictures are read from."""
    return Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}", "beonux-agent")


def is_ours(path: str) -> bool:
    """Whether the desktop may have written a picture there."""
    place = Path(path)
    return place.parent == folder() and place.suffix == ".png" and ".." not in place.parts


def taken(path: str) -> bytes:
    """What the file holds. It is gone afterwards, whatever happens."""
    if not is_ours(path):
        raise Damaged("it lies in another folder")
    try:
        file = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
        with open(file, "rb") as source:
            if not stat.S_ISREG(os.fstat(file).st_mode):
                raise Damaged("it is not a file")
            data = source.read(BIGGEST + 1)
    except OSError as fault:
        raise Damaged(f"it cannot be read: {fault.strerror}") from fault
    finally:
        forget(path)
    if len(data) > BIGGEST:
        raise Damaged("it is too large")
    return data


def forget(path: str) -> None:
    """Delete a picture that nobody waits for any more."""
    if is_ours(path):
        try:
            os.unlink(path)
        except OSError:
            pass  # It is gone already.


def parts(data: bytes) -> tuple[bytes, bytes]:
    """The head and the packed lines of a PNG file."""
    if not data.startswith(SIGNATURE):
        raise Damaged("it is not a PNG file")
    head, lines, place = b"", [], len(SIGNATURE)
    while place + 12 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, place)
        part = data[place + 8 : place + 8 + length]
        place += 12 + length
        if kind == b"IHDR":
            head = part
        elif kind == b"IDAT":
            lines.append(part)
    return head, b"".join(lines)


def unpacked(data: bytes) -> tuple[int, int, bytes]:
    """Width, height and the pixels, each of four bytes."""
    head, lines = parts(data)
    if len(head) != 13:
        raise Damaged("it has no head")
    width, height, *form = struct.unpack(">IIBBBBB", head)
    if form != [8, 6, 0, 0, 0] or not (0 < width <= LONGEST and 0 < height <= LONGEST):
        raise Damaged("its form is unknown")
    line = 4 * width + 1
    try:
        body = zlib.decompressobj().decompress(lines, line * height + 1)
    except zlib.error as fault:
        raise Damaged("its lines cannot be unpacked") from fault
    if len(body) != line * height or any(body[::line]):
        raise Damaged("its lines have another form")
    return width, height, b"".join(body[start + 1 : start + line] for start in range(0, len(body), line))


def difference(these: bytes, those: bytes) -> bytes:
    """Each byte less the byte at the same place, without a loop: Python counts with one long number."""
    count = len(these)
    low = int.from_bytes(b"\x7f" * count, "little")
    high = int.from_bytes(b"\x80" * count, "little")
    first, second = int.from_bytes(these, "little"), int.from_bytes(those, "little")
    # The highest bit of each byte is lent and given back, so no byte borrows from its neighbour.
    return (((first | high) - (second & low)) ^ (first ^ ~second) & high).to_bytes(count, "little")


def chunk(kind: bytes, data: bytes) -> bytes:
    """One part of a PNG file."""
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def packed(data: bytes) -> tuple[int, int, bytes]:
    """Width, height and the same picture as a small PNG file. The screen has no holes, so three bytes a pixel do."""
    width, height, pixels = unpacked(data)
    colours = bytearray(3 * width * height)
    for colour in range(3):
        colours[colour::3] = pixels[colour::4]
    line = 3 * width
    change = difference(bytes(colours), bytes(line) + bytes(colours[:-line]))
    lines = b"".join(UP + change[start : start + line] for start in range(0, len(change), line))
    head = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    file = SIGNATURE + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(lines, 1)) + chunk(b"IEND", b"")
    return width, height, file
