# Reader trace v1

Every newly completed fixture and public audit embeds one trace under each observation run. In the dashboard, select a run in **Reader execution trace** to inspect events, or download JSONL with one record per run. The JSON report additionally contains the raw score inputs. Earlier reports have no recorded timeline.

Each trace has a random trace ID, zero-based run index, schema, actor and task versions, oracle outcome and ordered events. The JSONL export adds the audit ID, scoring protocol and Chromium version. Each event has a sequence number, elapsed milliseconds from that run's start, event kind and structured data. Node identifiers are local to their captured document. The trace excludes page text, header values, form contents and request URLs. Public resource events stop being retained after the first 160 timeline entries; dropped counts are explicit. Sampling and decision events are retained.

## A first benchmark

Group records by protocol, Chromium version and task version. Count passed, failed and unscorable trials individually. The deterministic reader selects the first level-one AX heading. Its oracle requires exactly one visible native H1 with nonempty text and compares whitespace-normalized strings. Multiple headings or an absent oracle yield unscorable. A mismatch can reflect an intentional accessible name. This is a representation-agreement probe, not a general page-quality rating. Three runs of a URL are repeated observations of one page, not three independent sites.

Use sample events to inspect readiness transitions and resource events to explain incomplete capture. The observe/select/verify events record the reader's actual decision and numeric evidence. Model prompts, billed tokens, private reasoning and third-party agent actions are outside this collector. A blocked or crashed audit currently has a terminal audit status and no completed-run trace export.

To replay headline scoring offline from the full public audit JSON:

```python
import json
from public_scoring import report

with open("agentspeed-report.json", encoding="utf-8") as stream:
    saved = json.load(stream)
observation = saved["observation"]
replayed = report(observation["runs"], observation["chromium"])
assert replayed["scores"] == saved["scores"]
```

Use the scoring code revision matching the original protocol. This replay checks aggregation from stored observations. Re-running the live page can produce different timings or content.
