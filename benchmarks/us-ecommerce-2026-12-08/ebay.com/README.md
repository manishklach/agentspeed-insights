# ebay.com agent-readiness audit

Requested `https://www.ebay.com/` at 2026-12-08T08:39:30.862745+00:00. The audit took 6.219 seconds.

## Findings

The scanner stopped with **The site returned HTTP 403**.
The gateway recorded HTTP 403 for the homepage request to `www.ebay.com`.
There is no completed browser report for this attempt. PageSpeed, Webpage, Task Success, and Efficiency scores are unavailable.

## Collection evidence

The gateway recorded 2 request events. The raw archive includes the terminal outcome and every retained measurement.

[Download audit and gateway events](audit.json) · [Cohort and methodology](../README.md)

| Gateway request | HTTP status | Elapsed from start (s) | Request time (ms) | Decoded bytes |
|---|---:|---:|---:|---:|
| robots | 200 | 3.782 | 1125.0 | 24164 |
| homepage | 403 | 4.922 | 453.0 | 1740 |

[Download event stream for evaluation or debugging](trace.jsonl)
