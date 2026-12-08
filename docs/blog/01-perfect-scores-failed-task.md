# Two perfect scores, one failed task

A page can earn perfect marks on a small readiness scorecard and still send a reader to the wrong place. In a controlled AgentSpeed test, one link label made the difference between reaching the CSV export guide and landing in the import guide. The headline scores didn't move.

## One page change, three tasks

We built a synthetic website with paths for pricing, refunds, CSV import, and CSV export. Variant A labeled the export link “Read more.” Variant B labeled the same link “CSV export documentation.” The destinations, content, and other link labels stayed the same.

The scripted reader received three tasks: find the monthly Pro price, read the current refund policy, and reach the CSV export guide. Each task ran in five matched A/B pairs, alternating the variant order by pair. Each attempt started in a fresh offline Chromium context. An independently authored verifier checked the reader's submitted answer and its citation against the expected fixture evidence. The reader did not receive the answer key.

| What we measured | A: “Read more” | B: “CSV export documentation” |
|---|---:|---:|
| Verified completions within budget | 10/15 | 15/15 |
| Reached and verified the export guide | 0/5 | 5/5 |
| Verified Pro price | 5/5 | 5/5 |
| Verified refund policy | 5/5 | 5/5 |
| Fixture Agent PageSpeed (APS) | 100 | 100 |
| Fixture Agent Webpage (AWS) | 100 | 100 |
| Raw link-disambiguation diagnostic (AWS-03, 0–1) | 0.917 | 1.000 |

The unchanged pricing and refund results are useful controls. The page did not suddenly become better at every task. The observable effect was specific to the edited link and the task that depended on it.

## What a score hides, a trace can explain

One A trace, `csv-export-docs:5:A`, shows the reader observing the home page and then `/docs/import/csv`. It cited “Import CSV” from the page it actually found. The verifier marked the attempt incorrect: real evidence from the wrong destination is not proof that the task was completed. In the matched B attempt, the reader reached `/docs/export/csv`, cited “Export CSV,” and passed.

The fixture headline score was built from a small set of general readiness measurements. It did not grade link wording. The raw experimental link-disambiguation check did flag the difference. Together, the result and the diagnostic answer separate engineering questions: **Did the reader complete the task? What page property might explain the difference?**

That separation is the design worth testing. AgentSpeed reports readiness measurements, verified outcomes, and the evidence for each outcome side by side instead of combining them into another score. A team can rerun a failing journey after a change, check that unrelated journeys still work, and inspect the mismatch if a headline stays flat.

## Reproduce the result

The [archived study](../../benchmarks/verified-chromium-2026-12-08/README.md) includes the underlying [attempts](../../benchmarks/verified-chromium-2026-12-08/attempts.jsonl). Replay them without launching a browser:

```sh
python verified_browser.py replay benchmarks/verified-chromium-2026-12-08/attempts.jsonl
```

This was an actual sandboxed Chromium run with a deterministic reader, one synthetic site, and no live model. Five repeated attempts on the same fixture are not five independent sites. The result shows what this setup can detect; it does not estimate how often models take the wrong link on public pages. Testing whether diagnostics predict verified outcomes requires multiple templates, plausible fixes, model profiles, and entire templates held out from calibration. See the [benchmark guide](../VERIFIED_BENCHMARK.md) for the protocol and its limits.
