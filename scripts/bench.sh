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

for name, args in (("suggest", ["suggest", "distrobox"]), ("ask", ["ask", "verity"])):
    times = []
    for _ in range(20):
        start = time.perf_counter()
        subprocess.run(["python3", "usr/bin/beonux-assist", *args], check=True, stdout=subprocess.DEVNULL)
        times.append((time.perf_counter() - start) * 1000)
    print(f"  {name:<10} median {statistics.median(times):6.1f} ms, slowest {max(times):6.1f} ms")

request = b'{"jsonrpc": "2.0", "id": 1, "method": "ping"}\n'
sys.path[:0] = ["tests"]
from desktop_double import drawn, picture  # noqa: E402

screen = drawn(1568, 980)[0]
for name, work in (
    ("agent", lambda: subprocess.run(["python3", "usr/bin/beonux-agent"], input=request, check=True, stdout=subprocess.DEVNULL)),
    ("picture", lambda: picture.packed(screen)),
):
    times = []
    for _ in range(20):
        start = time.perf_counter()
        work()
        times.append((time.perf_counter() - start) * 1000)
    print(f"  {name:<10} median {statistics.median(times):6.1f} ms, slowest {max(times):6.1f} ms")
PY
