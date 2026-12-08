# amazon.com agent-readiness audit

Requested `https://www.amazon.com/` at 2026-12-08T08:35:05.757934+00:00. The audit took 12.438 seconds.

## Findings

The agent verified the expected brand in the document title. The single read returned 3 tokens.

| Cold run | Heading verification | Denied resource requests | Retained events |
|---:|---|---:|---:|
| 1 | unscorable | 1 | 9 |
| 2 | unscorable | 1 | 9 |
| 3 | unscorable | 1 | 9 |

### Content observed by the reader

- Median first usable content across the three runs was 1.79 s.
- Median semantic readiness across the three runs was 1.79 s.
- Visible H1 counts in run order were 0, 0, 0.

| Page measure | Score | Coverage | Score gate |
|---|---:|---:|---|
| APS | Unavailable | 100% | Resource collection incomplete |
| AWS | Unavailable | 100% | Resource collection incomplete |

**First usable content** (APS-01, measured). Render essential content in the initial document.

**Semantic structure** (AWS-01, measured). Review the title, main landmark and heading order.

**Observation token cost** (APS-04, measured). Remove repeated labels and redundant semantic wrappers.

The title task alone does not support headline ATS or AE scores.

## Collection evidence

The gateway recorded 6 request events. The raw archive includes the terminal outcome and every retained measurement.

[Download audit and gateway events](audit.json) · [Cohort and methodology](../README.md)

[Download event stream for evaluation or debugging](trace.jsonl)
