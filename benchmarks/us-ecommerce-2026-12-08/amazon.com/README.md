# amazon.com agent-readiness audit

Requested `https://www.amazon.com/` at 2026-12-08T08:38:44.391464+00:00. The audit took 11.14 seconds.

## Findings

The agent verified the expected brand in the document title. The single read returned 3 tokens.

| Cold run | Heading verification | Denied resource requests | Retained events |
|---:|---|---:|---:|
| 1 | unscorable | 1 | 9 |
| 2 | unscorable | 1 | 9 |
| 3 | unscorable | 1 | 9 |

### Content observed by the reader

- Median first usable content across the three runs was 1.54 s.
- Median semantic readiness across the three runs was 1.54 s.
- Visible H1 counts in run order were 0, 0, 0.

| Page measure | Score | Coverage | Score gate |
|---|---:|---:|---|
| APS | Unavailable | 100% | Resource collection incomplete |
| AWS | Unavailable | 100% | Resource collection incomplete |

**Semantic structure** (AWS-01, measured). Review the title, main landmark and heading order.

**Observation token cost** (APS-04, measured). Remove repeated labels and redundant semantic wrappers.

**First usable content** (APS-01, measured). Render essential content in the initial document.

The title task alone does not support headline ATS or AE scores.

## Collection evidence

The gateway recorded 6 request events. The raw archive includes the terminal outcome and every retained measurement.

[Download audit and gateway events](audit.json) · [Cohort and methodology](../README.md)

| Gateway request | HTTP status | Elapsed from start (s) | Request time (ms) | Decoded bytes |
|---|---:|---:|---:|---:|
| robots | 200 | 3.406 | 547.0 | 7947 |
| homepage | 200 | 3.953 | 625.0 | 3781 |
| robots | 200 | 5.593 | 625.0 | 7947 |
| homepage | 200 | 6.218 | 922.0 | 3781 |
| robots | 200 | 8.375 | 547.0 | 7947 |
| homepage | 200 | 8.922 | 484.0 | 3781 |

### Browser measurements

Navigation timings start inside Chromium after the initial gateway fetch.

| Run | First contentful paint (ms) | DOM ready (ms) | Script time (ms) | Browser task time (ms) |
|---:|---:|---:|---:|---:|
| 1 | 200.0 | 104.2 | 0.0 | 257.8 |
| 2 | 212.0 | 119.2 | 0.0 | 463.5 |
| 3 | 204.0 | 103.8 | 0.0 | 395.3 |

[Download event stream for evaluation or debugging](trace.jsonl)
