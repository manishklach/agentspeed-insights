# temu.com agent-readiness audit

Requested `https://www.temu.com/` at 2026-12-08T08:35:18.193756+00:00. The audit took 26.562 seconds.

## Findings

The agent verified the expected brand in the document title. The single read returned 15 tokens.

| Cold run | Heading verification | Denied resource requests | Retained events |
|---:|---|---:|---:|
| 1 | unscorable | 150 | 160 |
| 2 | unscorable | 144 | 152 |
| 3 | unscorable | 141 | 149 |

### Content observed by the reader

- Median first usable content across the three runs was 3.63 s.
- Median semantic readiness across the three runs was 4.72 s.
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

[Download event stream for evaluation or debugging](trace.jsonl)
