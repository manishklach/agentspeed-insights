# U.S. e-commerce homepage benchmark

The sample follows Similarweb's October 2026 U.S. Ecommerce & Shopping traffic ranking. All five sites received fresh audits on December 8. The U.S. designation describes the traffic used for site selection. The scanner ran from one local environment and did not independently verify its egress geography. [Ranking source](https://www.similarweb.com/top-websites/united-states/e-commerce-and-shopping/)

| U.S. traffic rank | Report, measurements and traces |
|---:|---|
| 1 | [Amazon](amazon.com/README.md) |
| 2 | [Walmart](walmart.com/README.md) |
| 3 | [eBay](ebay.com/README.md) |
| 4 | [Temu](temu.com/README.md) |
| 5 | [Etsy](etsy.com/README.md) |

Three sites completed the audit. Amazon had the fastest median time to first usable content (1.54 s), followed by Temu (3.69 s) and Walmart (9.49 s). Only Walmart produced a unique visible H1 that agreed with the accessibility tree in every cold run. eBay and Etsy both served robots.txt and then returned HTTP 403 on the homepage. Resource collection was incomplete for every rendered site, so headline page scores were withheld.

The [comparison CSV](measurements.csv) records timing medians, completed cold runs, title verification, gateway event counts and terminal outcomes. Empty timing and task fields mean the observation was unavailable.

## How to read the results

The scanner uses the same two checks as the [worldwide e-commerce experiment](../ecommerce-2026-12-08/README.md). On the first eligible render, the reader looks for the expected brand as a whole token in the document title and checks agreement with the DOM. Across three fresh Chromium contexts, it also tries to match the first accessibility-tree level-one heading to a unique visible HTML H1. These homepage checks measure brand recognition and heading access. Shopping tasks such as comparing prices require separate verified observations.

Each report links to the full retained audit JSON and an event stream in JSONL format. Completed reports include lab timings, metric coverage, per-run measurements, resource decisions, verification outcomes and any dropped-event counts. Stopped reports include gateway events and the terminal reason. Timing for each gateway request is measured by the host. The renderer emits its complete trace with the final report; early stops can leave only gateway evidence. The measurements use the production same-origin, robots and resource controls.

## Reproduction

Use scanner revision `0d25670` and the benchmark overlay in this directory. Build the standard worker and gateway following the [worker guide](../../docs/LOCAL_PUBLIC.md). From a separate checkout, run:

```sh
docker build -t agentspeed-us-ecommerce:v1 benchmarks/us-ecommerce-2026-12-08
python benchmarks/us-ecommerce-2026-12-08/collect.py
python benchmarks/us-ecommerce-2026-12-08/render.py
```
