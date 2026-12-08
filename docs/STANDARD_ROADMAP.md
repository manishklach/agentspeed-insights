# AgentSpeed: road to an independently runnable benchmark

The alpha is a measurement instrument, not a ranking. The first proof is that separately written code can replay a bundle and reach the same task verdicts, and a site team can change one thing and reproduce the effect. Preserve distinct versions for the task suite, action and observation protocol, trace envelope, verifier, and scorecard. Keep lab results separate from future field data.

## Milestone 1: v0.2 conformance before more attempts

- Define stable observed action IDs, typed answer and citation formats, and explicit recovery actions. Add gold cases for invalid arguments, valid actions on the wrong target, premature answers, abstentions, ungrounded answers, exhausted budgets and blocked capture. Record these distinctly even when all are non-completions.
- Keep the headline **verified within all budgets / scheduled attempts**. Also show eligibility, success among eligible attempts, and success by fixed time/tool-call budgets. Never substitute completed runs for the scheduled denominator. Scope all numbers to the declared agent, model, harness, browser and task distribution.
- Publish a conformance corpus with positive and negative cases, versioned schemas and an offline verify/replay CLI. Different runners and a separately written verifier should agree on every golden verdict and count, not on wall times. Require filesystem-safe, checksum-verified bundle ingestion and tests for missing, duplicated and reordered records.
- Keep APS/AWS as diagnostics. Compare them with simpler baselines such as page size, first contentful paint and link-label/accessibility checks before calling either a predictor.

## Milestone 2: collect a 2,400-attempt pilot with real variation

Target **20 independently designed, owned or explicitly consented templates × 4 tasks × 2 matched page variants × 3 pinned agent profiles × 5 pairs = 2,400 attempts**. Include navigation, fact extraction, selection and reversible interaction on synthetic systems. Stratify by site type and repair mechanism, for example generic labels, delayed content, ambiguous controls and hidden state. For the first wave, use a reference reader and two model-backed agents. Freeze the prompt and adapter within each paired comparison, balance A/B order and keep timeouts, refusals and blocked attempts.

Hold out **five entire templates and all their derived variants** (600 attempts) from calibration. Ship a small public conformance set without leaking private holdout keys. Report absolute success counts, per-task/profile results and uncertainty grouped by template and matched pairs. The row count is a collection target, not a power calculation. Report sensitivity to template mix and model choice before pooling.

## Milestone 3: publish traces labs can actually use

| Group | Minimum fields |
| --- | --- |
| Run manifest | Corpus and task version, fixture digest, browser/OS/runner/model/adapter versions, observation mode, budgets, seed if available and pair assignment |
| Attempt | Stable ID, task and variant, ordered observation and action records, sanitized failure reason, elapsed times, resource/action counts and model usage only where reliably reported |
| Ground truth | Typed oracle version, evidence references, verifier decision, terminal outcome and eligibility |
| Rights and export | Collection permission, evidence retention/redaction level, redistribution terms per shard, schema, dataset card, checksums and provenance |

Use full snapshots only on fixtures or with explicit consent for retention and publication. On other sites preserve policy-respecting aggregate and redacted events; don't publish cookies, headers with credentials, customer records, hidden model reasoning or indiscriminate page bodies. Do not infer permissions from public availability. Provide versioned shards in JSONL first, analytics-friendly tables later, and an optional OpenTelemetry mapping rather than a mandatory vendor stack. Never overwrite an already distributed version to fix a scoring error: issue a corrected version and publish the diff.

## Adoption gate

Before promoting a headline as a standard, ask two independent labs and one site team to reproduce the fixture outcomes, test a real regression and report mismatches. Make the reference CLI easy to use in CI, publish public change review and compatibility rules, and require an independent implementation rather than self-certification. Scale toward 50–100 templates and 10,000+ deliberately sampled attempts only once the contract and review workflow hold up. Do not publish a universal ranking until held-out results support its interpretation and it remains stable across reasonable agent profiles.

Design references: [PageSpeed lab and field reporting](https://developers.google.com/speed/docs/insights/v5/about), [WebArena-Verified](https://servicenow.github.io/webarena-verified/), [MLPerf inference rules and compliance](https://mlcommons.org/benchmarks/inference-datacenter/), and [OpenTelemetry GenAI conventions](https://github.com/open-telemetry/semantic-conventions-genai).
