# etsy.com agent-readiness audit

Requested `https://www.etsy.com/` at 2026-12-08T08:40:03.476918+00:00. The audit took 7.047 seconds.

## Findings

The scanner stopped with **The site returned HTTP 403**.
The gateway recorded HTTP 403 for the homepage request to `www.etsy.com`.
There is no completed browser report for this attempt. PageSpeed, Webpage, Task Success, and Efficiency scores are unavailable.

## Collection evidence

The gateway recorded 2 request events. The raw archive includes the terminal outcome and every retained measurement.

[Download audit and gateway events](audit.json) · [Cohort and methodology](../README.md)

| Gateway request | HTTP status | Elapsed from start (s) | Request time (ms) | Decoded bytes |
|---|---:|---:|---:|---:|
| robots | 200 | 5.187 | 797.0 | 55534 |
| homepage | 403 | 6.0 | 297.0 | 776 |

[Download event stream for evaluation or debugging](trace.jsonl)
