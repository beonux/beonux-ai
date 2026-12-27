# Benchmarks (beonux-ai)

`make bench` times the command 20 times without a model. That is the shortest wait before any answer.

| Scenario | Median | Slowest | Environment |
| :--- | ---: | ---: | :--- |
| `beonux-assist suggest` | 202 ms | 219 ms | Mac, Python 3.12, 2026-12-27 |
| `beonux-assist ask` | 203 ms | 213 ms | Mac, Python 3.12, 2026-12-27 |

Most of that is Python starting. Not measured yet: answers from the model, memory while it runs, and anything on Beonux itself.
