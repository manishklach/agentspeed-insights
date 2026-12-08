# temu.com agent-readiness audit

Requested `https://www.temu.com/` at 2026-12-08T08:39:37.083611+00:00. The audit took 26.328 seconds.

## Findings

The agent verified the expected brand in the document title. The single read returned 15 tokens.

| Cold run | Heading verification | Denied resource requests | Retained events |
|---:|---|---:|---:|
| 1 | unscorable | 159 | 161 |
| 2 | unscorable | 166 | 161 |
| 3 | unscorable | 159 | 161 |

### Content observed by the reader

- Median first usable content across the three runs was 3.69 s.
- Median semantic readiness across the three runs was 3.69 s.
- Visible H1 counts in run order were 0, 0, 0.

| Page measure | Score | Coverage | Score gate |
|---|---:|---:|---|
| APS | Unavailable | 100% | Resource collection incomplete |
| AWS | Unavailable | 100% | Resource collection incomplete |

**First usable content** (APS-01, measured). Render essential content in the initial document.

**Semantic readiness** (APS-02, measured). Reduce changes to headings and controls during initial rendering.

**Actionable readiness** (APS-03, measured). Expose a visible, named control as soon as it can be used.

The title task alone does not support headline ATS or AE scores.

## Collection evidence

The gateway recorded 6 request events. The raw archive includes the terminal outcome and every retained measurement.

[Download audit and gateway events](audit.json) · [Cohort and methodology](../README.md)

| Gateway request | HTTP status | Elapsed from start (s) | Request time (ms) | Decoded bytes |
|---|---:|---:|---:|---:|
| robots | 200 | 3.516 | 625.0 | 8239 |
| homepage | 200 | 4.141 | 1125.0 | 441673 |
| robots | 200 | 10.391 | 781.0 | 8239 |
| homepage | 200 | 11.172 | 1188.0 | 458856 |
| robots | 200 | 17.719 | 484.0 | 8239 |
| homepage | 200 | 18.203 | 1719.0 | 458082 |

### Browser measurements

Navigation timings start inside Chromium after the initial gateway fetch.

| Run | First contentful paint (ms) | DOM ready (ms) | Script time (ms) | Browser task time (ms) |
|---:|---:|---:|---:|---:|
| 1 | 1352.0 | 2698.4 | 1310.4 | 3721.6 |
| 2 | 976.0 | 2600.2 | 1826.8 | 4546.8 |
| 3 | 1716.0 | 3008.5 | 1304.5 | 4688.0 |

[Download event stream for evaluation or debugging](trace.jsonl)
