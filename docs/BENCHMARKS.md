# Benchmarks (beonux-ai)

`make bench` times each scenario 20 times without a model. That is the shortest wait before any answer. It also stops the checks on GitHub when the median of one goes over its limit: 1,000 ms for the first two, 600 ms for the others.

| Scenario | Median | Slowest | Environment |
| :--- | ---: | ---: | :--- |
| `beonux-assist suggest` | 202 ms | 219 ms | Mac, Python 3.12, 2026-12-27 |
| `beonux-assist ask` | 203 ms | 213 ms | Mac, Python 3.12, 2026-12-27 |
| `beonux-agent`, from its start to its first answer | 140 ms | 179 ms | GEEKOM A9 Max, busy, Python 3.15, 2026-12-29 |
| A picture of 1568 by 980 packed for an agent | 124 ms | 157 ms | GEEKOM A9 Max, busy, Python 3.15, 2026-12-29 |

The last two were measured while other programs used every core, so a calm computer is faster. The first two took 395 ms and 323 ms in the same minute.

Most of that is Python starting. Not measured yet: answers from the model, memory while it runs, and anything on Beonux itself.
