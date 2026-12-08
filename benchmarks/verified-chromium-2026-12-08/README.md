# Verified Chromium fixture smoke study

Five pairs per task on a synthetic site with the scripted HTML reader. This was an actual sandboxed Chromium run using custom Chromium 158.0.8127.0 and Playwright 1.58.0, not the default bundled browser or a live model. No public site was accessed. Only the CSV export link label changed.

| Variant | Verified within budget | Fixture APS | Fixture AWS | Diagnostic link clarity (AWS-03) |
|---|---:|---:|---:|---:|
| A | 10/15 | 100 | 100 | 0.917 |
| B | 15/15 | 100 | 100 | 1.000 |

Docs navigation went from 0/5 to 5/5; the price and refund controls stayed at 5/5 each. The old fixture composite missed the change, but the link diagnostic did not. This is one test case, not an estimate of how models respond to link wording. The model API was tested with a mock, not used for this study.

Replay the archived result with `python verified_browser.py replay benchmarks/verified-chromium-2026-12-08/attempts.jsonl`. [Raw attempts and lab inputs](attempts.jsonl).
