# walmart.com agent-readiness audit

Requested `https://www.walmart.com/` at 2026-12-08T08:38:55.553078+00:00. The audit took 35.281 seconds.

## Findings

The agent verified the expected brand in the document title. The single read returned 8 tokens.

| Cold run | Heading verification | Denied resource requests | Retained events |
|---:|---|---:|---:|
| 1 | passed | 146 | 155 |
| 2 | passed | 146 | 155 |
| 3 | passed | 146 | 155 |

### Content observed by the reader

- Median first usable content across the three runs was 9.49 s.
- Median semantic readiness across the three runs was 9.49 s.
- Visible H1 counts in run order were 1, 1, 1.

| Page measure | Score | Coverage | Score gate |
|---|---:|---:|---|
| APS | Unavailable | 100% | Resource collection incomplete |
| AWS | Unavailable | 100% | Resource collection incomplete |

**First usable content** (APS-01, measured). Render essential content in the initial document.

**Semantic readiness** (APS-02, measured). Reduce changes to headings and controls during initial rendering.

**Actionable readiness** (APS-03, measured). Expose a visible, named control as soon as it can be used.

The title task alone does not support headline ATS or AE scores.

## Collection evidence

The gateway recorded 9 request events. The raw archive includes the terminal outcome and every retained measurement.

[Download audit and gateway events](audit.json) · [Cohort and methodology](../README.md)

| Gateway request | HTTP status | Elapsed from start (s) | Request time (ms) | Decoded bytes |
|---|---:|---:|---:|---:|
| robots | 200 | 4.344 | 468.0 | 3479 |
| homepage | 200 | 4.812 | 2000.0 | 361210 |
| robots | 200 | 14.75 | 1094.0 | 3479 |
| homepage | 200 | 15.844 | 4125.0 | 361210 |
| robots | 200 | 26.359 | 422.0 | 3479 |
| homepage | 200 | 26.781 | 938.0 | 361210 |

### Browser measurements

Navigation timings start inside Chromium after the initial gateway fetch.

| Run | First contentful paint (ms) | DOM ready (ms) | Script time (ms) | Browser task time (ms) |
|---:|---:|---:|---:|---:|
| 1 | 3168.0 | 6386.2 | 3540.5 | 5529.9 |
| 2 | 2696.0 | 5110.0 | 2715.7 | 4608.5 |
| 3 | 892.0 | 5418.3 | 3985.9 | 5527.5 |

[Download event stream for evaluation or debugging](trace.jsonl)
