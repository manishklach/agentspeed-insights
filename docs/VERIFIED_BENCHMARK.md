# Verified Task Benchmark v0.1

Start with a controlled regression check, not an industry score. The first profile parses a synthetic HTML site with a deterministic scripted reader using Python's standard library. It does not run Chromium, call a model, fetch public URLs, or measure real agent latency. It is intentionally separate from APS and AWS.

## Run and replay

```sh
python verified_benchmark.py run --pairs 5 --trace verified-attempts.jsonl
python verified_benchmark.py replay verified-attempts.jsonl
python -m unittest -v test_verified_benchmark
```

The same demo is available in the dashboard under **Verified task benchmark → Run fixture comparison**, and from the local API at `GET /v1/verified-benchmark/demo`.

Three tasks run against both variants in alternating order: find the monthly Pro price, read the current refund policy, and reach the CSV export documentation. The variants contain the same facts and destinations. Only the label of the export link changes from “Read more” to “CSV export documentation”. The first two tasks are negative controls. The actor receives a prompt and observations, not the independently authored expected values. This is a deliberately small, fixed-word reader for a fixture signal, not a general-purpose reader.

Expected smoke-test outcomes at five pairs: A **10/15**, B **15/15**; both controls are **5/5** in both variants, and docs navigation is **0/5** in A, **5/5** in B. These numbers verify the fixture and pipeline, not an effect size for models or public sites. Use `--actions 1` to see known failures reported as zero completions rather than unavailable evidence.

## Counting and replay

- The primary quantity is verified completion within budget over **all scheduled attempts**. Eligibility is also reported; access denial, unavailable oracle and runner error remain separate and are excluded only from eligibility.
- Successful responses must exactly match typed ground truth and cite the expected evidence on an observed fixture path. The scheduled attempt trace stores observations, elapsed microseconds, the answer, citation, verification and one terminal outcome. Fixture timing is local process timing, not navigation or model latency. Observation bytes count the JSON representation supplied by this fixture, not HTTP transfer or billed model tokens.
- The first JSONL line is a versioned manifest with the fixture digest, profile, actor, verifier, paired schedule and budgets. Replay checks identifiers, event timings, duplicate/missing attempts and verdict consistency. It reproduces summaries from recorded data; replay is not cryptographic attestation of how a runner obtained its observations.

Next: use a pinned Chromium adapter on an owned staged fixture, then a separately labeled model profile with measured token usage where available. Validate whether APS and AWS predict held-out task outcomes before treating either score as a benchmark.

The [JSON Schema](../schemas/verified-benchmark-v1.schema.json) describes each JSONL line. Cross-record requirements such as uniqueness, schedule completeness, event timing and verifier agreement are enforced by replay.
