# instagram.com agent-readiness audit

Requested `https://www.instagram.com/` at 2026-12-08T08:31:35.252152+00:00. The audit took 5.063 seconds.

## Findings

The scanner stopped with **Robots restriction**.
The broker evaluated the robots policy for AgentSpeed and declined the requested path. This records the scanner's parser decision for this URL and user agent.
A separate robots-only replay reproduced the decision. Its matched path is the parser's normalized representation. [Inspect the policy decision](robots-replay.json)
There is no completed browser report for this attempt. PageSpeed, Webpage, Task Success, and Efficiency scores are unavailable.

## Collection evidence

The gateway recorded 1 request events. The raw archive includes the terminal outcome and every retained measurement.

[Download audit and gateway events](audit.json) · [Cohort and methodology](../README.md)

[Download event stream for evaluation or debugging](trace.jsonl)
