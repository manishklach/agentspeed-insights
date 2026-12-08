"""Render repository insight pages from the archived collector evidence."""
from pathlib import Path
import json
import csv

HOSTS = ["amazon.com", "walmart.com", "ebay.com", "temu.com", "etsy.com"]
summary = []

ROOT = Path(__file__).resolve().parent
for file in sorted(ROOT.glob("*/audit.json")):
    data = json.loads(file.read_text())
    report = data.get("report", {})
    events = data["gatewayEvents"]
    runs = report.get("observation", {}).get("runs", [])
    lines = [f"# {file.parent.name} agent-readiness audit", "",
             f"Requested `{data['url']}` at {data['startedUtc']}. The audit took {data['durationSeconds']} seconds.",
             "", "## Findings", ""]
    if not report:
        reason = data["error"]
        lines.append(f"The scanner stopped with **{reason}**.")
        if reason == "Robots restriction":
            lines.append("The broker evaluated the robots policy for AgentSpeed and declined the requested path. This records the scanner's parser decision for this URL and user agent.")
            if (file.parent/"robots-replay.json").exists():
                lines.append("A separate robots-only replay reproduced the decision. Its matched path is the parser's normalized representation. [Inspect the policy decision](robots-replay.json)")
        elif "budget" in reason.lower() or "limit exceeded" in reason.lower():
            served = sum(e["resource"] == "homepage" and e.get("status") == 200 for e in events)
            lines.append(f"The gateway received HTTP 200 for the homepage {served} times before collection stopped. The renderer returns browser traces at the end of the three-run audit, so only the gateway timeline survived this stop. The site's task readiness remains unresolved.")
        else:
            for event in events:
                if event.get("status",0) >= 400:
                    lines.append(f"The gateway recorded HTTP {event['status']} for the {event['resource']} request to `{event['host']}`.")
        lines.append("There is no completed browser report for this attempt. PageSpeed, Webpage, Task Success, and Efficiency scores are unavailable.")
    else:
        task = next((r["taskAudit"] for r in runs if r.get("taskAudit")),None)
        if task:
            count = task['steps'][0]['inputTokens']
            lines.append(f"The agent {'verified' if task['passed'] else 'could not verify'} the expected brand in the document title. The single read returned {count} {'token' if count == 1 else 'tokens'}.")
        else:
            lines.append("The title task produced no observation.")
        lines += ["", "| Cold run | Heading verification | Denied resource requests | Retained events |",
                  "|---:|---|---:|---:|"]
        for i,r in enumerate(runs,1):
            trace = r["trace"]
            lines.append(f"| {i} | {trace['outcome']} | {r['denied']} | {len(trace['events'])} |")
        readings = {m["id"]:m for m in report["metrics"]}
        lines += ["", "### Content observed by the reader", ""]
        for key in ("APS-01", "APS-02"):
            metric = readings[key]
            if metric["raw"] is not None:
                lines.append(f"- Median {metric['label'].lower()} across the three runs was {metric['raw']/1000:.2f} s.")
        counts = [e["data"]["visibleH1Count"] for r in runs for e in r["trace"]["events"] if e["kind"]=="verify"]
        lines.append("- Visible H1 counts in run order were " + ", ".join(map(str,counts)) + ".")
        lines += ["", "| Page measure | Score | Coverage | Score gate |", "|---|---:|---:|---|"]
        for key, score in report["scores"].items():
            value = score["value"] if score["value"] is not None else "Unavailable"
            lines.append(f"| {key.upper()} | {value} | {score['coverage']:.0%} | {', '.join(score['reasons']) or 'Passed'} |")
        metrics = sorted((m for m in report["metrics"] if m.get("remediation")),key=lambda m:m["normalized"])
        for m in metrics[:3]:
            lines += ["", f"**{m['label']}** ({m['id']}, {m['status']}). {m['remediation']}"]
        lines += ["", "The title task alone does not support headline ATS or AE scores."]
    lines += ["", "## Collection evidence", "", f"The gateway recorded {len(events)} request events. The raw archive includes the terminal outcome and every retained measurement.",
              "", "[Download audit and gateway events](audit.json) · [Cohort and methodology](../README.md)"]
    records = [dict(stream="gateway", **e) for e in events]
    lines += ["", "| Gateway request | HTTP status | Elapsed from start (s) | Request time (ms) | Decoded bytes |",
              "|---|---:|---:|---:|---:|"]
    for e in events:
        if e["resource"] in ("robots","homepage"):
            lines.append(f"| {e['resource']} | {e.get('status','Unavailable')} | {e['elapsedSeconds']} | {e['durationMs']} | {e.get('decodedBytes','Unavailable')} |")
    if runs:
        lines += ["", "### Browser measurements", "", "Navigation timings start inside Chromium after the initial gateway fetch.",
                  "", "| Run | First contentful paint (ms) | DOM ready (ms) | Script time (ms) | Browser task time (ms) |",
                  "|---:|---:|---:|---:|---:|"]
        for i,r in enumerate(runs,1):
            values = [r["labPerformance"].get(k) for k in ("fcpMs","domReadyMs","scriptMs","taskMs")]
            lines.append("| " + str(i) + " | " + " | ".join("Unavailable" if v is None else f"{v:.1f}" for v in values) + " |")
    measurements = {m["id"]:m["raw"] for m in report.get("metrics",[])}
    summary.append(dict(rank=HOSTS.index(file.parent.name)+1,domain=file.parent.name,outcome=data["status"],
                        reason=data.get("error",""),coldRuns=len(runs),titleVerified=task["passed"] if runs and task else None,
                        firstUsableMs=measurements.get("APS-01"),semanticReadyMs=measurements.get("APS-02"),
                        gatewayEvents=len(events),auditSeconds=data["durationSeconds"]))
    for run in runs:
        trace = run["trace"]
        records.extend(dict(stream="reader", traceId=trace["traceId"], runIndex=trace["runIndex"], **e)
                       for e in trace["events"])
        if "taskAudit" in run:
            records.append(dict(stream="task", runIndex=trace["runIndex"], **run["taskAudit"]))
    records.append(dict(stream="terminal",status=data["status"],reason=data.get("error"),
                        durationSeconds=data["durationSeconds"]))
    (file.parent/"trace.jsonl").write_text("".join(json.dumps(r)+"\n" for r in records),encoding="utf-8")
    lines += ["", "[Download event stream for evaluation or debugging](trace.jsonl)"]
    (file.parent/"README.md").write_text("\n".join(lines)+"\n",encoding="utf-8")

summary.sort(key=lambda row:row["rank"])
if len(summary) == len(HOSTS):
    with (ROOT/"measurements.csv").open("w",newline="",encoding="utf-8") as output:
        writer=csv.DictWriter(output,fieldnames=summary[0].keys())
        writer.writeheader()
        writer.writerows(summary)
