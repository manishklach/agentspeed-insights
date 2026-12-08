# Five-site agent-readiness benchmark

The cohort is the first five domains in Similarweb's October 2026 worldwide traffic ranking. Each audit requested the desktop homepage from one local worker environment. [Ranking source](https://www.similarweb.com/top-websites/)

| Rank | Service | Insight report |
|---:|---|---|
| 1 | Google | [Open report](google.com/README.md) |
| 2 | YouTube | [Open report](youtube.com/README.md) |
| 3 | Facebook | [Open report](facebook.com/README.md) |
| 4 | Instagram | [Open report](instagram.com/README.md) |
| 5 | ChatGPT | [Open report](chatgpt.com/README.md) |

## Measurement

The shared read-only task asks the agent to identify the service from its document title. Verification requires a whole-token brand match and agreement with the DOM title. This task runs once on an eligible rendered homepage. The standard reader also attempts to identify and verify a visible level-one heading across three cold browser contexts. A single task gives insufficient evidence for ATS or AE headlines.

The renderer uses the production broker, isolation, robots handling, resource budgets and same-origin policy. A stopped job yields its terminal reason and gateway observations. Completed jobs retain all scanner output including timings, metric coverage and bounded traces. Gateway events record resource class, status, byte counts and elapsed time. Headers, payloads and query strings are omitted.

## Reproduction

Use scanner revision `f9f8833` and the benchmark overlay in this directory. Build the standard worker and gateway following the [public-worker guide](../../docs/LOCAL_PUBLIC.md). From the repository root run the following in a separate checkout to preserve the archived data.

```sh
docker build -t agentspeed-top-five:v1 benchmarks/top-five-2026-12-08
python benchmarks/top-five-2026-12-08/collect.py
```
