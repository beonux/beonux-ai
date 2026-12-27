"""Fail unless the tests run at least FLOOR percent of the lines of beonux-assist.

Uses the standard library only. A line counts when Python gives it code.
"""

from __future__ import annotations

import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "usr/bin/beonux-assist"
# The last line, which starts the command, runs only when the file is started by itself.
FLOOR = 99.0


def lines_of(code: types.CodeType) -> set[int]:
    """Lines with code, in this block and the blocks inside it."""
    found = {line for _, _, line in code.co_lines() if line}
    for inner in code.co_consts:
        if isinstance(inner, types.CodeType):
            found |= lines_of(inner)
    return found


def main() -> int:
    """Run the tests, write down the lines they reach, and compare."""
    name = str(TARGET)
    seen: set[int] = set()

    def trace(frame: types.FrameType, _event: str, _arg: object):
        if frame.f_code.co_filename != name:
            return None
        seen.add(frame.f_lineno)
        return trace

    sys.settrace(trace)
    result = unittest.TextTestRunner(verbosity=0).run(
        unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    )
    sys.settrace(None)
    lines = lines_of(compile(TARGET.read_text(encoding="utf-8"), name, "exec"))
    reached = 100 * len(lines & seen) / len(lines)
    print(
        f"[coverage] {reached:.1f}% of {len(lines)} lines, at least {FLOOR}% needed. Not reached: {sorted(lines - seen)}"
    )
    return 0 if result.wasSuccessful() and reached >= FLOOR else 1


if __name__ == "__main__":
    sys.exit(main())
