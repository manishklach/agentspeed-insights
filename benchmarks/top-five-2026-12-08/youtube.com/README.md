# youtube.com agent-readiness audit

Requested `https://www.youtube.com/` at 2026-12-08T08:30:22.488651+00:00. The audit took 67.079 seconds.

## Findings

The agent verified the expected brand in the document title. The single read returned 1 token.

| Cold run | Heading verification | Denied resource requests | Retained events |
|---:|---|---:|---:|
| 1 | unscorable | 5 | 50 |
| 2 | unscorable | 5 | 40 |
| 3 | unscorable | 5 | 45 |

| Page measure | Score | Coverage | Score gate |
|---|---:|---:|---|
| APS | Unavailable | 47% | Coverage below 80%, Resource collection incomplete |
| AWS | Unavailable | 67% | Coverage below 80%, Resource collection incomplete |

**First usable content** (APS-01, censored). Render essential content in the initial document.

**Semantic readiness** (APS-02, censored). Reduce changes to headings and controls during initial rendering.

**Semantic structure** (AWS-01, measured). Review the title, main landmark and heading order.

The title task alone does not support headline ATS or AE scores.

## Collection evidence

The gateway recorded 45 request events. The raw archive includes the terminal outcome and every retained measurement.

[Download audit and gateway events](audit.json) · [Cohort and methodology](../README.md)

[Download event stream for evaluation or debugging](trace.jsonl)
