# AgentSpeed Insights

AgentSpeed Insights measures how much work a browser-based agent must do to obtain usable content and how clearly the resulting page exposes its structure and controls. Enter a URL in the local dashboard to run three Chromium observations, inspect the evidence behind each metric, compare two audits, and download the results as JSON.

| Question | Score | Example evidence |
| --- | --- | --- |
| How quickly and efficiently can the agent obtain a usable representation? | Agent PageSpeed (APS) | Time to stable content, transferred bytes, observation tokens per 100 useful tokens |
| How clearly does the page describe what an agent can read and operate? | Agent Webpage (AWS) | Heading order, accessible names, hit targets, structured data and state semantics |

Both scores use provisional, deterministic weights. The application runs locally without an LLM account. The proposed Agent Web Performance Standard (AWPS) is a research specification. See the [innovation notes](docs/INNOVATION.md) for the hypotheses and their validation limits.

## Benchmark evidence and technical notes

Start with the [verified Chromium study](benchmarks/verified-chromium-2026-12-08/README.md): a clearer docs link improved task completion even though both fixture headline scores stayed at 100. The [dataset card](benchmarks/verified-chromium-2026-12-08/DATASET_CARD.md) documents the archived attempts and the deterministic packaging command. The [benchmark guide](docs/VERIFIED_BENCHMARK.md) explains how to run and replay experiments.

- [Why perfect scores missed a failed task](docs/blog/01-perfect-scores-failed-task.md)
- [From a browser trace to a replayable dataset](docs/blog/02-from-browser-trace-to-replayable-dataset.md)
- [What zero completed tasks can tell us](docs/blog/03-what-zero-completions-tell-us.md)
- [Local-model dataset](benchmarks/verified-local-model-2026-12-08/DATASET_CARD.md)
- [v0.1.0-alpha.1 release notes](docs/releases/v0.1.0-alpha.1.md)

- [Roadmap for conformance, trace collection, and adoption](docs/STANDARD_ROADMAP.md)

## First audit in fixture mode

Use Python 3.11. The commands below use PowerShell from the project root.

```powershell
git clone https://github.com/manishklach/agentspeed-insights.git
cd agentspeed-insights
python -m pip install -r requirements.txt
python -m playwright install chromium
python server.py
```

Open [the local dashboard](http://127.0.0.1:8765). Select the semantic fixture and click **Analyze page**. Then analyze the unlabeled fixture and select the semantic audit as its baseline. Inspect the change in button-name coverage and the raw accessibility tree. The fixture protocol stores HTML, rendered observations and measurement inputs for replay. Stop the server with Ctrl+C.

## Audit a public webpage

Use Docker with a Linux engine. Run these commands in the same project directory after installing the Python and Chromium dependencies above. Stop any existing AgentSpeed server before starting the public-enabled server.

```powershell
docker build -f Dockerfile.worker -t agentspeed-worker:dev .
docker build -f Dockerfile.gateway -t agentspeed-gateway:dev .
python verify_isolation.py
$env:AGENTSPEED_PUBLIC="1"
python server.py
```

Enter an eligible HTTP(S) URL, such as `https://example.com/`. The local API accepts one active job. A temporary gateway pins a public IPv4 destination and port. A separate Chromium container has direct network access disabled and receives eligible responses through the broker. Each audit creates three fresh browser contexts. The dashboard stores the report in a local SQLite database and exposes a local permalink after completion. Public-page reports retain numeric diagnostics. [Setup and supported scope](docs/LOCAL_PUBLIC.md)

## Reading a report

- **Metric values** show per-run measurements, their median where available, units, normalization endpoints, weights and suggested remediation.
- **Coverage** measures the fraction of applicable metric weight that received a score. An absent control can make a check inapplicable. A collection failure can leave an applicable value unknown.
- **Headline scores** require sufficient coverage, critical observations and an eligible capture. On pages that depend on third-party resources, the dashboard can show a separately labeled captured-page estimate. The export retains the withheld headline as `null`.
- **Comparison** reports candidate minus baseline in the original measurement units. The API checks the protocol and Chromium version. For timing comparisons, also keep the host and network conditions consistent.

The public protocol is `brokered-dom-experimental-0.3`. The public registry has 14 identifiers. The five-metric fixture protocol is `fixture-dom-0.2`. The public worker uses same-origin GET requests and performs no scripted interaction with production controls. Cross-origin dependencies, access restrictions and unsupported response encodings can limit an audit. The single-user server binds to loopback. Multi-tenant hosting and corpus calibration remain open engineering work.

## Local API

| Method | Route | Result |
| --- | --- | --- |
| GET | `/v1/protocols` | Fixture URLs and public-mode availability |
| POST | `/v1/audits` | Submit a JSON body with a `url` field. Returns 202 and an audit ID |
| GET | `/v1/audits/{id}` | Poll the job state |
| GET | `/v1/audits/{id}/report` | Read a completed JSON report |
| GET | `/v1/audits/{id}/export` | Download the report as an attachment |
| GET | `/v1/audits` | List recent audits |
| GET | `/v1/compare?baseline={id}&candidate={id}` | Compare compatible completed audits |

Submissions require the dashboard's loopback Host and Origin. The API returns 403 for ineligible destinations, 429 when another audit is running and 409 for incompatible comparisons. Keep one server process per database.

## Verification

Dashboard tests start an isolated server on an available loopback port.

```powershell
python -m unittest -v
```

To include the optional live dashboard-to-export test, build both images first, run `python verify_isolation.py`, set `$env:AGENTSPEED_TEST_PUBLIC="1"`, and rerun the suite. The live test contacts example.com. Fixture tests cover delayed content, unlabeled controls, complexity, replay and sampling before the document body exists.

## Source map

| Area | Entry points |
| --- | --- |
| Dashboard, local API and history | `index.html`, `app.js`, `style.css`, `server.py` |
| Controlled fixtures and replay | `fixtures.py`, `collector.py`, `scoring.py` |
| Public collection and isolation | `public_worker.py`, `supervisor.py`, `live.py`, `worker.py` |
| Egress and transfer accounting | `broker.py`, `gateway.py`, `transport.py`, `wire.py` |
| Metric definitions and report generation | `structural.py`, `awps.py`, `public_scoring.py`, `rules.py` |

See the [engineering specification](docs/SPEC.md), [implementation status](docs/IMPLEMENTATION_STATUS.md), [threat model](docs/THREAT_MODEL.md) and [worker qualification notes](docs/WORKER.md).

### Desktop lab timings and agent diagnostics

Public runs collect first contentful paint and DOM content loaded from the browser performance timeline. Script execution and main-thread task time are cumulative Chromium counters sampled at the end of capture. The report shows the median across three runs and the observed range. Intercepted navigation begins after the initial gateway fetch, so browser-clock timings and end-to-end agent readiness use different start points. These are local lab observations. Field Core Web Vitals, population percentiles and Lighthouse scores are outside this protocol.

Expand agent diagnostics to inspect per-run pass rates for link disambiguation, control hit targets, programmatic input labels, state semantics and visible-name agreement. Priority improvements include the raw run values and the provisional good endpoint.
See [reader execution traces](docs/TRACES.md) for per-run event timelines, JSONL benchmark exports and offline score replay.

See [AgentSite and representation discovery](docs/AGENTSITE.md) for the rationale behind the unscored Markdown-alternate diagnostic.

### Run a v2 task audit

In the local dashboard, analyze `https://fixtures.invalid/task-lab` for the eight-task offline pack. Open **Agent task performance** for provisional task success and efficiency, token counts, and the step sequence for each task. Download the task audit to inspect the verifier evidence and metric weights. The pack runs once after the first cold page measurement. The time metric currently starts at the first task action on the loaded page.

With the qualified public worker enabled, `https://example.com/` also runs a read-only document-title task with an independently authored expected answer. Single-task public packs withhold headline scores. Other URLs retain their existing page audit. The waterfall counts observations returned to the scripted reader, so content the reader never requested contributes zero tokens. The dollar estimate uses illustrative rates recorded in the export.

API clients can submit `POST /v1/task-audits` with the local Origin header and a JSON body containing `url` and `taskPack` (`core-fixture.v0.1` or `example-title.v0.1`). Poll `/v1/task-audits/{id}` and fetch `/report`, `/export`, or `/tasks/{taskId}` under that job.

## Product evidence and content provenance

Analyze the [public demo product](https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html) with the public worker, or use the offline fixtures `https://fixtures.invalid/product-detail` and `https://fixtures.invalid/product-detail-partial`. Open **What could the agent verify?** and expand a field to inspect its URL, selector, observed value and timing. The known product has five independently authored reference answers. Other URLs receive image availability and text provenance observations; a product understanding score requires a matching reference. [Benchmark results](benchmarks/product-evidence-2026-12-08/README.md)

Asset times are the first sampled observations during the bounded collection window. The image metric checks that an image has loaded, has dimensions and intersects the viewport. Alt text and JSON-LD are separate evidence channels. The controlled swatch check verifies a screenshot pixel. This protocol does not interpret arbitrary photographs or measure the instant of paint.

Declared AI share is the number of visible words under a publisher's `data-content-origin="ai-generated"` declaration divided by all counted visible words. An explicit `human-authored` declaration counts toward human share; other words have unknown origin. These are self-declarations specific to this instrument. It counts text in the rendered main document, excluding hidden content; it does not estimate the origin of images, code, or unmarked prose. Empty and truncated samples have unavailable shares. **Compare with baseline** shows the percentage-point change in median declared AI share for compatible three-run audits of the same requested URL. Changes can reflect disclosure practices as well as content.

### Run the verified-task fixture comparison

Use **Run fixture comparison** in the dashboard, or run `python verified_benchmark.py run --trace verified-attempts.jsonl` without browser dependencies. This separate scripted fixture measures correct completions within budget on two page variants and exports replayable evidence. It does not measure model performance. See the [benchmark guide](docs/VERIFIED_BENCHMARK.md) for the tasks, expected controls, and replay command.

For an isolated Chromium run of the same tasks, use `python verified_browser.py run --trace chromium-fixture.jsonl`. The [benchmark guide](docs/VERIFIED_BENCHMARK.md#chromium-and-optional-model-profile) explains the optional model profile, provider usage, and how to interpret the paired APS/AWS and task measurements.

## License

Original software, source fixtures, and associated documentation are available under the [MIT License](LICENSE). Benchmark archives and dataset bundles have separate [data rights and publication terms](benchmarks/DATA-RIGHTS.md). [Third-party notices](THIRD_PARTY_NOTICES.md) cover the vendored Chromium profile; third-party dependencies and model weights retain their own terms.
