# Five e-commerce homepage audits

The cohort follows Similarweb's October 2026 worldwide Ecommerce & Shopping traffic ranking. Amazon.com and Amazon.in have separate traffic ranks. The scanner ran on December 8, 2026. [Ranking source](https://www.similarweb.com/top-websites/e-commerce-and-shopping/)

| Rank | Report and traces | Title task | Median first usable content | Heading or access finding |
|---:|---|---|---:|---|
| 1 | [Amazon.com](amazon.com/README.md) | Verified | 1.79 s | Zero visible H1s across three cold runs |
| 2 | [Temu](temu.com/README.md) | Verified | 3.63 s | Zero visible H1s across three cold runs |
| 3 | [eBay](ebay.com/README.md) | Unreached | Unavailable | Homepage returned HTTP 403 |
| 4 | [Amazon.in](amazon.in/README.md) | Verified | 1.44 s | Zero visible H1s across three cold runs |
| 5 | [Ozon](ozon.ru/README.md) | Unreached | Unavailable | Robots redirects exceeded the scanner limit |

Only one of five homepages completed in the [previous worldwide cohort](../top-five-2026-12-08/README.md), compared with three of five here. Both studies measure brand identification and heading verification. Product discovery, pricing and checkout would require separately verified tasks. Same-origin collection restrictions affected every completed capture.

## Measurement

The shared read-only task asks the agent to identify the service from its document title. Verification requires a whole-token brand match and agreement with the DOM title. This task runs once on an eligible rendered homepage. The standard reader also attempts to identify and verify a visible level-one heading across three cold browser contexts. A single task gives insufficient evidence for ATS or AE headlines.

The renderer uses the production broker, isolation, robots handling, resource budgets and same-origin policy. A stopped job yields its terminal reason and gateway observations. Completed jobs retain all scanner output including timings, metric coverage and bounded traces. Gateway events record resource class, status, byte counts and elapsed time. Headers, payloads and query strings are omitted.

## Reproduction

Use scanner revision `f9f8833` and the benchmark overlay in this directory. Build the standard worker and gateway following the [public-worker guide](../../docs/LOCAL_PUBLIC.md). From the repository root run the following in a separate checkout to preserve the archived data.

```sh
docker build -t agentspeed-ecommerce:v1 benchmarks/ecommerce-2026-12-08
python benchmarks/ecommerce-2026-12-08/collect.py
```
