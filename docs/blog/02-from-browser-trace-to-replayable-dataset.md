# From browser trace to replayable benchmark dataset

A benchmark number should survive the question “What happened to the attempts that didn't pass?” AgentSpeed's verified-task format starts with a schedule and keeps a record for each attempt. That makes a result inspectable and gives a future dataset a clear unit of evidence: an attempted task, under a named profile and budget, with a recorded outcome.

## The artifact is the run, not just the leaderboard row

The [archived Chromium run](../../benchmarks/verified-chromium-2026-12-08/README.md) contains a JSONL manifest followed by 30 attempt records. The manifest declares the suite, fixture digest, actor, verifier, budgets, number of pairs, browser environment, and independent lab observations. A record identifies a task, pair, and variant. It carries observed paths and elapsed times, observation sizes, the submitted answer and citation, verification, and the final outcome. The browser profile also has slots for model-call timing and provider-reported token usage. The archived study has no model calls.

Each of these fields serves a purpose:

| Evidence | Question it can answer |
|---|---|
| Task, pair, variant, fixture digest | Did the two attempts belong to the same controlled comparison? |
| Browser build, actor, profile, budget | Are these results scoped to the same measurement conditions? |
| Observed paths, answer, citation | What did the actor do, and what evidence did it use? |
| Verification, outcome, schedule | Did the attempt succeed, and was it counted even when it didn't? |

The fixture tests make a useful distinction between a failure and missing evidence. A known wrong answer is a failed attempt. A blocked observation, unavailable oracle, or runner error has its own outcome instead of being silently dropped or treated as a wrong answer. The primary rate uses all scheduled attempts; eligibility is also reported. This lets readers see which part of the result reflects verified task performance and which part reflects measurement coverage.

## Two different kinds of reproducibility

**Replay** takes the saved JSONL and recomputes the result without opening Chromium or calling a model. The [format schema](../../schemas/verified-browser-v1.schema.json) describes the envelope; the CLI also checks the cross-record schedule, version, timing, and verification. For example, deleting a failed attempt makes the schedule incomplete rather than improving the score.

**Rerun** performs fresh observations using the declared fixture, actor, browser, and profile. It can produce different times or model choices. Archive the original outputs, and use repeated runs and independent environments to learn how much the result varies. Replay does not prove the provenance of a trace, and a matching replay alone cannot show agreement across machines.

```sh
python verified_browser.py replay benchmarks/verified-chromium-2026-12-08/attempts.jsonl
```

## What belongs in a separately published dataset

The [dataset packager](../../tools/package_verified_dataset.py) builds a separate checksum-verified bundle for either reviewed study. Each bundle contains the manifest, schema, attempt records, dataset card, replay summary, and provenance. The bundles are ready for review, not yet posted to an external registry. The dataset card should explain how tasks and answers were authored, what the actor could see, which failure classes count in which denominators, and which fixture or site groups were held out. A file checksum can establish the identity of the downloadable artifact; it still cannot attest to how those observations were acquired.

Useful trace detail and safe publication are separate decisions. For an owned synthetic site, it is reasonable to retain task prompts and visible evidence. For public or authenticated runs, a proposed release policy should default to minimal structured events and summaries, with reviewed evidence samples and explicit collection scope. Do not publish credentials, personal data, account content, unrestricted request or response bodies, or private debugging fields. Record that evidence was withheld when that changes what a reader can verify.

The innovation to test is a workflow rather than another rank: a site owner can make one small change, rerun a named journey, and give someone else enough evidence to verify how the outcome was scored. Start with the [benchmark guide](../VERIFIED_BENCHMARK.md) and the [30 archived attempts](../../benchmarks/verified-chromium-2026-12-08/attempts.jsonl).
