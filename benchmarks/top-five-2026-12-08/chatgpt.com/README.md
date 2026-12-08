# chatgpt.com agent-readiness audit

Requested `https://chatgpt.com/` at 2026-12-08T08:31:40.322826+00:00. The audit took 98.218 seconds.

## Findings

The scanner stopped with **Transfer limit exceeded**.
The gateway received HTTP 200 for the homepage 2 times before collection stopped. The renderer returns browser traces at the end of the three-run audit, so only the gateway timeline survived this stop. The site's task readiness remains unresolved.
There is no completed browser report for this attempt. PageSpeed, Webpage, Task Success, and Efficiency scores are unavailable.

## Collection evidence

The gateway recorded 74 request events. The raw archive includes the terminal outcome and every retained measurement.

[Download audit and gateway events](audit.json) · [Cohort and methodology](../README.md)

[Download event stream for evaluation or debugging](trace.jsonl)
