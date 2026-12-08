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

## Chromium and optional model profile

Install the repo's pinned dependencies and browser:

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python verified_browser.py run --trace chromium-fixture.jsonl
python verified_browser.py replay chromium-fixture.jsonl
```

This profile opens a fresh offline Chromium context for each attempt. The browser route serves only the bundled fixture at a synthetic hostname; it cannot follow public links. The scripted reader parses visible DOM observations. A separate lab pass captures existing fixture APS/AWS diagnostics before the paired trials. The report puts those values beside verified outcomes and per-task percentage-point differences, not into a combined score.

Add `--model EXACT-DATED-SNAPSHOT` and supply `OPENAI_API_KEY` in your local environment to run the optional OpenAI Responses reader. The runner sends only the synthetic task and visible fixture observations to the API with storage disabled in the request. This option makes billable API requests; begin with `--pairs 1`. User URLs, account content, and provider credentials are not placed in the benchmark trace. The model only selects an observed link index or submits a typed answer and citation; it has no direct browser or network access. The exported manifest records the browser, model, reader protocol, budgets and lab inputs. Token counts come from the API response and remain unavailable when not completely reported. The offline scripted Chromium and model profiles are not interchangeable baselines.

The Chromium export extends the fixture trace with `browserSchema`, environment/lab metadata, and per-attempt model-call timing and usage. Replay validates the profile signature and verifies the same attempt schedule and answers without launching a browser or calling a model. The pinned Playwright browser is the default. A custom executable is recorded separately and those timings are not the pinned baseline. The sandbox is enabled by default.

One matched site and three tasks are a smoke test. In particular, the existing lab APS/AWS can be unchanged for a link-label change that affects navigation. Do not infer prediction, tune weights, or claim model effectiveness from the demo. The next evidence gate is repeated runs across different controlled page templates and fixes, with entire templates held out and compared with simple timing/accessibility baselines.

The runner also reports the raw experimental link-disambiguation check (AWS-03) on these fixture observations. This is a diagnostic, not a run of the brokered public protocol. The older five-metric fixture headline does not grade link wording; the raw check can surface the change even when the headline grades are tied.

See the [archived Chromium smoke study](../benchmarks/verified-chromium-2026-12-08/README.md) for the actual scripted run, raw paired attempts, and replay command.

The [Chromium JSON Schema](../schemas/verified-browser-v1.schema.json) validates the browser-profile JSONL envelope. The CLI replay additionally checks cross-record consistency and re-runs the outcome verifier.

New Chromium runs retain a fixture-only debug timeline per attempt: exactly what the reader saw (headings, paragraphs, and links), navigation and selection events, HTTP status for fulfilled fixture documents, model decision timing and provider-reported token counts, verification outputs, terminal outcome, and error class/phase if available. The debug timeline keeps no provider credentials, request headers, hidden reasoning, or arbitrary exception strings. Do not enable this fixture-only retention for third-party pages. Older compact archives still replay. A publishable bundle should have a dataset card, checksums, schema, and replayed summary, and be reviewed before release.

### Local model without an API key

Install optional Node dependency `node-llama-cpp@3.22.4` alongside the repo, obtain trusted GGUF weights separately, and run:

```sh
npm install --no-save node-llama-cpp@3.22.4
python verified_browser.py run --pairs 1 --actions 5 --model qwen2.5-0.5b-instruct-q4_k_m --local-gguf /path/to/model.gguf --trace local-model.jsonl
python verified_browser.py replay local-model.jsonl
```

This CPU reference adapter starts a new local model process for each decision. Timing includes that setup, so do not compare it with warmed or hosted model measurements. The trace records hashes of the weights and runner, plus token counts emitted by the local runtime. Those counts are not billing. The weights are not included in the repository or dataset bundles. The benchmark separately records which synthetic observations and action instructions were available to the model; no account or model API is used in this mode.
