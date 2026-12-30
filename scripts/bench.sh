#!/usr/bin/env bash
# Time the assistant without a model: what a person waits for before any answer. Then the
# door for agents: until it names its tools, and until a picture is ready for the model.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
home=$(mktemp -d)
trap 'rm -rf "$home"' EXIT
mkdir -p "$home/beonux"
echo '{"allow_file_read": false}' > "$home/beonux/ai-policy.json"
XDG_CONFIG_HOME="$home" XDG_RUNTIME_DIR="$home" python3 - <<'PY'
import statistics
import subprocess
import sys
import time

sys.path[:0] = ["tests"]
from desktop_double import drawn, picture  # noqa: E402

REQUEST = b'{"jsonrpc": "2.0", "id": 1, "method": "ping"}\n'
SCREEN = drawn(1568, 980)[0]


def program(name, *words, typed=b""):
    """Start one of our programs and wait until it ends."""
    subprocess.run(["python3", f"usr/bin/{name}", *words], input=typed, check=True, stdout=subprocess.DEVNULL)


# The most that the middle one of 20 may take, in milliseconds: about five times what a machine of
# GitHub needs, so a slow one passes and a program that became slow does not.
late = 0
for name, most, work in (
    ("suggest", 1000, lambda: program("beonux-assist", "suggest", "distrobox")),
    ("ask", 1000, lambda: program("beonux-assist", "ask", "verity")),
    ("agent", 600, lambda: program("beonux-agent", typed=REQUEST)),
    ("picture", 600, lambda: picture.packed(SCREEN)),
):
    times = []
    for _ in range(20):
        start = time.perf_counter()
        work()
        times.append((time.perf_counter() - start) * 1000)
    middle = statistics.median(times)
    late += middle > most
    print(f"  {name:<10} median {middle:6.1f} ms, slowest {max(times):6.1f} ms, may take {most} ms")
sys.exit(f"{late} of 4 took longer than they may." if late else 0)
PY
