#!/usr/bin/env bash
# Time the assistant without a model: what a person waits for before any answer.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
home=$(mktemp -d)
trap 'rm -rf "$home"' EXIT
mkdir -p "$home/beonux"
echo '{"local_endpoint": "http://127.0.0.1:9/", "allow_file_read": false}' > "$home/beonux/ai-policy.json"
XDG_CONFIG_HOME="$home" python3 - <<'PY'
import statistics
import subprocess
import time

for name, args in (("suggest", ["suggest", "distrobox"]), ("ask", ["ask", "verity"])):
    times = []
    for _ in range(20):
        start = time.perf_counter()
        subprocess.run(["python3", "usr/bin/beonux-assist", *args], check=True, stdout=subprocess.DEVNULL)
        times.append((time.perf_counter() - start) * 1000)
    print(f"  {name:<10} median {statistics.median(times):6.1f} ms, slowest {max(times):6.1f} ms")
PY
