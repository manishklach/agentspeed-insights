# Dataset card: AgentSpeed verified Chromium fixture, 2026-12-08

**Dataset ID:** `agentspeed-verified-chromium-2026-12-08`
**Status:** Synthetic smoke-study data. Not a live-web or model-quality benchmark.

## What was collected

Thirty attempts: three tasks, five matched pairs per task, and one attempt per variant in each pair. Each attempt uses a fresh, offline Chromium context with a synthetic HTML website. Only the CSV export link label changes between A and B. The actor is the deterministic scripted HTML reader, not a model. Price and refund retrieval are negative controls. The browser used Playwright 1.58.0 with custom Chromium 158.0.8127.0, sandbox enabled, at 1365 × 768, en-US and UTC. The trace manifest records wall-time and action budgets, fixture identities, browser configuration and separate lab observations.

The archive covers all scheduled attempts, including five incorrect baseline navigation attempts. The overall result is 10/15 in A and 15/15 in B. This shows sensitivity to the fixture's link change under the scripted policy, not an effect size for models, live websites, other tasks, or other browser builds.

## Files and verification

- `attempts.jsonl`: One run manifest followed by thirty attempts. Attempt rows contain observation timestamps in microseconds, relative fixture paths, observation byte counts, answers, evidence citations, outcome and terminal information. The manifest contains per-run lab measurements. Full DOM snapshots, images, network traffic, browser console logs, and process internals are not retained in this archive. The model-call list is empty. Absence of a field or null is not a measurement of zero.
- `verified-browser-v1.schema.json`: JSONL envelope schema. Shape validation alone does not establish that the attempt schedule or outcomes are correct.
- `summary.json`: Aggregate report reproduced by replay. Replay checks the schedule and recomputes outcome verification from recorded data; it does not rerun Chromium or authenticate how the capture was made.
- `provenance.json`: Study identity, source revision, and the reviewed trace's SHA-256.
- `SHA256SUMS`: Member-file checksums; it intentionally does not hash itself.

On a local checkout of [AgentSpeed Insights at revision 763832e](https://github.com/manishklach/agentspeed-insights/tree/763832e90762e332f46dadb17cc4bdb74841b097), run:

```sh
python verified_browser.py replay /path/to/extracted/attempts.jsonl
```

To create the package from a checkout containing this card and its packager:

```sh
python tools/package_verified_dataset.py --output agentspeed-verified-chromium-2026-12-08.zip
```

## Privacy, scope and rights

The source is an owned synthetic fixture. There are no third-party web pages, accounts, user inputs, API keys, or live model requests in this study. Prices and refund terms are invented. Do not put customer URLs, credentials, host logs, or unrestricted browsing observations into this package. The packager accepts only the explicitly reviewed archive; any future capture needs a separate scope and redaction review.

This card does not grant a license. Confirm and explicitly attach the maintainer-approved dataset license and any required attribution before redistributing or publishing this bundle independently. A public GitHub repository is not, by itself, a statement of dataset reuse rights. Browser binaries and model weights are not included.
