const el = id => document.getElementById(id);
let active;
let activeMetrics = [];
async function api(path, options) {
  const response = await fetch(path, options);
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Request failed");
  return body;
}
api("/v1/protocols").then(({urls,public:enabled}) => {
  for (const url of urls) el("fixtures").append(new Option(url,url));
  if (!new URLSearchParams(location.search).has("audit")) el("url").value = enabled ? "https://example.com/" : urls[0];
  if (enabled) document.querySelector("label[for=url]").textContent="Webpage URL";
}).catch(() => { el("status").textContent="Unable to load audit settings. Check the local server and reload."; });
const urlInput = el("url");
urlInput.addEventListener("input", () => {
  urlInput.setCustomValidity("");
  el("status").textContent = "";
});
document.querySelector("form").onsubmit = async event => {
  event.preventDefault();
  const typed = urlInput.value.trim();
  try {
    const absolute = /^https?:\/\//i.test(typed);
    if (!absolute && !/^(?:[a-z0-9-]+\.)+[a-z0-9-]+(?::\d+)?(?:[/?#]|$)/i.test(typed)) throw new Error();
    if (/[\s\\]/.test(typed)) throw new Error();
    urlInput.value = new URL(absolute ? typed : "https://" + typed).href;
  } catch {
    urlInput.setCustomValidity("Enter a domain like www.cnbc.com or a full HTTP or HTTPS URL.");
    urlInput.reportValidity();
    return;
  }
  const button = event.target.querySelector("button");
  button.disabled = true;
  el("result").hidden = true;
  el("access").hidden = true;
  el("status").textContent = "Collecting three cold browser runs…";
  try {
    const {auditId} = await api("/v1/audits",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({url:el("url").value})});
    const path = "/v1/audits/"+auditId;
    let state;
    do {
      await new Promise(resolve => setTimeout(resolve,500));
      const job = await api(path);
      if (job.status === "blocked") {
        el("access-summary").textContent = job.error + ". Page content and readiness could not be assessed in this audit.";
        el("access").hidden = false;
        el("status").textContent = "Collection stopped.";
        return;
      }
      state = job.status;
    } while (state === "running");
    if (state !== "completed") throw new Error("Browser collection failed.");
    await showReport(auditId);
    history.replaceState(null, "", "?audit="+auditId);
  } catch(error) { el("status").textContent=error.message; }
  finally { button.disabled=false; }
};
el("compare").onclick = async () => {
  try {
    const deltas = await api("/v1/compare?baseline="+el("baseline").value+"&candidate="+active+"&provenance=1");
    const table = document.createElement("table");
    const head = table.createTHead().insertRow();
    for (const label of ["Metric","Candidate minus baseline"]) {
      const th=document.createElement("th"); th.textContent=label; head.append(th);
    }
    const body=table.createTBody();
    for (const metric of activeMetrics) {
      const row=body.insertRow();
      row.insertCell().textContent=metric.label || metric.id;
      const delta=deltas[metric.id];
      row.insertCell().textContent=Number.isFinite(delta) ? delta.toFixed(2)+" "+metric.unit : "Unavailable";
    }
    if (Number.isFinite(deltas.declaredAIShare)) {
      const row=body.insertRow();
      row.insertCell().textContent="Declared AI share of visible text";
      row.insertCell().textContent=deltas.declaredAIShare.toFixed(1) + " percentage points";
    }
    el("delta").replaceChildren(table);
  }
  catch(error) { el("delta").textContent=error.message; }
};




function showAgentReading(report) {
  const panel = el("agent-reading");
  panel.replaceChildren();
  const metrics = new Map(report.metrics.map(metric => [metric.id, metric]));
  function measurement(id, format) {
    const metric = metrics.get(id);
    const value = metric?.raw ?? report.awpsDiagnostics?.metrics?.[id]?.median;
    return Number.isFinite(value) ? format(value) : "Measurement unavailable";
  }
  function add(title, description) {
    const term = document.createElement("dt");
    const detail = document.createElement("dd");
    term.textContent = title;
    detail.textContent = description;
    panel.append(term, detail);
  }
  add("Initial HTML reader", measurement("APS-06", n =>
    (100*n).toFixed(1)+"% token overlap with the rendered main text (or body text when no main element exists)."));
  const declarations = report.observation?.runs?.map(run => run.checks?.markdownAlternates) || [];
  if (declarations.length && declarations.every(Number.isInteger))
    add("Declared Markdown alternatives",declarations.join(" / ")+" link declarations across runs. Destination content was not fetched.");
  const seconds = n => (n/1000).toFixed(2)+" s";
  add("Rendered page reader", "First readable text or actionable control: "+measurement("APS-01", seconds)+
    ". Stable text and control signatures: "+measurement("APS-02", seconds)+".");
  add("Accessibility-tree reader", measurement("APS-04", n =>
    n.toFixed(1)+" estimated role-and-name tokens per 100 rendered content tokens. Counts use the audit word-and-punctuation tokenizer."));
}

function renderDiagnostics(runs) {
  const lab = el("lab-values");
  lab.replaceChildren();
  for (const [key, label] of [["fcpMs","First contentful paint"],["domReadyMs","DOM content loaded"],["scriptMs","Script execution"],["taskMs","Main-thread task time"]]) {
    const values = runs.map(run => run.labPerformance?.[key]).filter(Number.isFinite).sort((a,b) => a-b);
    const tile = document.createElement("article");
    const number = document.createElement("strong");
    number.textContent = values.length === 3 ? (values[1]/1000).toFixed(2)+" s" : "Unavailable";
    tile.append(label, number);
    if (values.length) tile.append("Observed range: "+values[0].toFixed(0)+"–"+values.at(-1).toFixed(0)+" ms");
    lab.append(tile);
  }
  if (!runs.some(run => run.labPerformance)) {
    lab.textContent = "This saved audit predates lab timing capture or uses the fixture protocol. Run a new public URL audit for browser timings.";
  }
  const list = el("check-list");
  list.replaceChildren();
  const checks = [
    ["uniqueLinks","Distinguishable link destinations","Links sharing a label within one landmark should lead to the same destination."],
    ["hitTest","Reachable control targets","A visible on-screen control should receive a hit at its center."],
    ["inputLabels","Programmatic input labels","A reader needs a programmatic label to identify the purpose of a field."],
    ["explicitState","Observable control state","A disclosure or toggle should expose its current state."],
    ["structuredVisibleName","Structured and visible names","Recognized structured entities should agree with names visible on the page."]
  ];
  for (const [key,title,description] of checks) {
    const values=runs.map(run=>run.checks?.[key]);
    const observed=values.filter(Number.isFinite).sort((a,b)=>a-b);
    const details=document.createElement("details");
    const summary=document.createElement("summary");
    const result=observed.length===3 ? Math.round(observed[1]*100)+"% passed" : "Insufficient applicable evidence";
    summary.textContent=title+" · "+result;
    const evidence=document.createElement("p");
    evidence.textContent=description+" Pass rate by run: "+values.map(v=>Number.isFinite(v)?Math.round(v*100)+"%":"unmeasured").join(", ")+".";
    details.append(summary,evidence);
    list.append(details);
  }
}

function grade(score) {
  return score >= 90 ? "good" : score >= 50 ? "mixed" : "poor";
}

function scoreRing(score) {
  const ns = "http://www.w3.org/2000/svg";
  const ring = document.createElementNS(ns,"svg");
  ring.setAttribute("viewBox","0 0 100 100");
  ring.setAttribute("role","img");
  ring.setAttribute("aria-label",score === null ? "Score unavailable" : score+" out of 100");
  ring.setAttribute("class","ring "+(score === null ? "" : grade(score)));
  function circle(color) {
    const node = document.createElementNS(ns,"circle");
    for (const [key,value] of Object.entries({cx:50,cy:50,r:43,fill:"none",stroke:color,"stroke-width":7}))
      node.setAttribute(key,value);
    ring.append(node);
    return node;
  }
  circle("#e0e6ee");
  if (score !== null) {
    const arc = circle("currentColor");
    arc.setAttribute("pathLength","100");
    arc.setAttribute("stroke-dasharray",score+" "+(100-score));
    arc.setAttribute("transform","rotate(-90 50 50)");
  }
  const number = document.createElementNS(ns,"text");
  number.setAttribute("x","50"); number.setAttribute("y","59");
  number.setAttribute("text-anchor","middle");
  number.textContent = score === null ? "—" : score;
  ring.append(number);
  return ring;
}

function filterMetrics() {
  for (const row of document.querySelectorAll("#measurements-table tbody tr"))
    row.hidden = el("metric-group").value !== "all" && row.dataset.kind !== el("metric-group").value;
}
el("metric-group").addEventListener("change",filterMetrics);

function showVerdict(runs) {
  const panel = el("verdict-panel");
  panel.hidden = !runs.length;
  if (panel.hidden) return;
  const products = runs.map(r => r.productEvidence).filter(e => e?.facts?.length);
  let rating, reason;
  if (products.length) {
    const finished = products.filter(e => e.complete).length;
    const missing = [...new Set(products.flatMap(e => e.facts.filter(f => !f.passed).map(f => f.label.toLowerCase())))];
    const observed = products.map(e => e.firstEvidenceMs).filter(Number.isFinite).sort((a,b) => a-b);
    rating = finished === runs.length ? "Pass for the product lookup." :
      finished ? "Unreliable for the product lookup." : "Failed the product lookup.";
    reason = "The reader verified every required fact in " + finished + " of " + runs.length + " runs.";
    if (missing.length) reason += " I would withhold answers about " + missing.join(", ") + " wherever verification failed.";
    if (observed.length === runs.length) {
      const mid = Math.floor(observed.length/2);
      const median = (observed[mid] + observed[Math.floor((observed.length-1)/2)])/2;
      reason += " Median wait for the first verified fact was " + (median/1000).toFixed(2) + " s.";
    }
  } else {
    const traces = runs.map(r => r.trace).filter(Boolean);
    const verified = traces.filter(t => t.outcome === "passed").length;
    rating = "Insufficient evidence to rate product understanding.";
    reason = traces.length ? "The reader verified the main heading in " + verified + " of " + traces.length +
      " runs. That check alone cannot establish whether I could quote the right price or stock level." :
      "This capture contains no verified product facts.";
  }
  el("verdict-rating").textContent = rating;
  el("verdict-reason").textContent = reason;
}

function showEvidence(runs) {
  const observations = runs.map(run => run.productEvidence).filter(Boolean);
  el("evidence-panel").hidden = !observations.length;
  if (!observations.length) return;
  const picker = el("evidence-run");
  picker.replaceChildren(...observations.map((_,i) => new Option("Run " + (i+1),i)));
  const time = ms => ms == null ? "Unobserved" : (ms/1000).toFixed(2) + " s";
  function display() {
    const e = observations[Number(picker.value)];
    const cards = el("evidence-scores"), facts = el("evidence-facts");
    cards.replaceChildren(); facts.replaceChildren();
    if (e.facts.length) {
      for (const [label,value] of [["First verified evidence",time(e.firstEvidenceMs)],
             ["Verified understanding",e.understanding + "/100"],["Product task",e.complete ? "Complete" : "Incomplete"]]) {
        const card = document.createElement("div"), title = document.createElement("h3"), score = document.createElement("strong");
        title.textContent = label; score.textContent = value; card.append(title,score); cards.append(card);
      }
      for (const f of e.facts) {
        const detail = document.createElement("details"), heading = document.createElement("summary"), citation = document.createElement("p");
        heading.textContent = f.label + " · " + (f.passed ? "Verified" : "Unverified");
        citation.textContent = f.citation ? [f.citation.verifiedText, f.citation.selector, f.citation.rowHeader,
          f.citation.url, "First observed " + time(f.firstSeenMs)].filter(Boolean).join(" · ") : "No matching evidence at the final observation.";
        detail.append(heading,citation); facts.append(detail);
      }
    } else {
      cards.textContent = "Product understanding is unassessed. This URL has no authored product answers.";
    }
    el("evidence-assets").textContent = "First loaded image in the viewport: " + time(e.firstPictureMs) +
      (e.productImageSelector ? ". First product image: " + time(e.firstProductPictureMs) + " (" + e.productImageSelector + "). Verified product name from image alt text: " + time(e.firstVerifiedAltMs) + ". From structured data: " + time(e.firstStructuredNameMs) + "." : ".");
    if (e.visualCheck) {
      const v = e.visualCheck;
      el("evidence-assets").textContent += " Rendered center pixel " + v.observed +
        (v.passed ? " matched " : " differed from ") + v.expected + " at " + time(v.verifiedAtMs) + ".";
    }
    const p = e.provenance, c = p.counts;
    el("evidence-provenance").textContent = (c.unknown && !c.ai && !c.human ? "Authorship unknown for all counted words. " : "") + (p.declaredAIShare == null ? "Share unavailable" : p.declaredAIShare + "% declared AI-generated") +
      " · " + c.ai + " declared AI, " + c.human + " declared human, " + c.unknown + " unknown words. " +
      (p.complete ? "Based on publisher markup in the captured page." : "Text traversal limit reached.");
  }
  picker.onchange = display; display();
}

function showTraces(auditId, report, runs) {
  const trials = runs.map(run => run.taskTrial).filter(Boolean);
  el("docs-task").hidden = trials.length === 0;
  if (trials.length) {
    const passed = trials.filter(trial => trial.passed).length;
    el("task-completion").textContent = trials[0].task.title + " · verified in " + passed + " of " + trials.length + " cold runs.";
    el("task-evidence").textContent = JSON.stringify(trials, null, 2);
  }
  const rows = runs.filter(run => run.trace).map(run => ({
    auditId, protocol: report.protocol, chromium: report.observation.chromium,
    ...run.trace
  }));
  el("trace-panel").hidden = rows.length === 0;
  if (!rows.length) return;
  const selector = el("trace-run");
  selector.replaceChildren();
  for (const [index,row] of rows.entries())
    selector.append(new Option("Run "+(row.runIndex+1)+" · "+row.outcome,index));
  function timeline() {
    const row = rows[Number(selector.value)];
    el("trace-timeline").textContent = row.events.map(e =>
      e.seq+"  +"+e.elapsedMs+" ms  "+e.kind+"  "+JSON.stringify(e.data)
    ).join("\n")+"\nDropped events: "+JSON.stringify(row.droppedEvents);
  }
  selector.onchange = timeline;
  timeline();
  el("trace-export").onclick = () => {
    const blob = new Blob([rows.map(row => JSON.stringify(row)).join("\n")+"\n"],{type:"application/x-ndjson"});
    const href = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href=href; link.download="agentspeed-"+auditId+"-traces.jsonl"; link.click();
    setTimeout(()=>URL.revokeObjectURL(href),1000);
  };
}

async function showReport(auditId) {
  const path = "/v1/audits/"+auditId;
  const report = await api(path+"/report");
  active = auditId;
  activeMetrics = report.metrics;
  showAgentReading(report);
  const runs = report.observation?.runs || [];
  showVerdict(runs);
  showEvidence(runs);
  showTraces(auditId,report,runs);
  const pack = runs.find(run => run.taskAudit)?.taskAudit;
  el("task-pack").hidden = !pack;
  if (pack) {
    const tasks = pack.tasks ?? [{taskId:pack.task, steps:pack.steps, failure:pack.passed ? null : "Unverified"}];
    el("pack-summary").textContent = (pack.completed ?? Number(pack.passed)) + " of " + tasks.length + " tasks completed · " + pack.pack;
    el("pack-scores").replaceChildren();
    for (const [key, title] of [["ATS","Task success"],["AE","Agent efficiency"]]) {
      const card = document.createElement("p");
      card.textContent = title + " · " + (pack.scores[key]?.value ?? "Unavailable") + " (provisional)";
      el("pack-scores").append(card);
    }
    el("pack-waterfall").replaceChildren();
    for (const [bucket,count] of Object.entries(pack.tokenWaterfall)) {
      const label = document.createElement("dt"), value = document.createElement("dd");
      const meter = document.createElement("meter");
      meter.max = Math.max(1, Object.values(pack.tokenWaterfall).reduce((sum,n) => sum+n,0));
      meter.value = count; meter.setAttribute("aria-label",bucket + " share");
      label.textContent = bucket; value.append(meter, " " + count + " tokens");
      el("pack-waterfall").append(label,value);
    }
    el("pack-tasks").replaceChildren();
    for (const task of tasks) {
      const details = document.createElement("details"), summary = document.createElement("summary"), list = document.createElement("ol");
      summary.textContent = task.taskId + " · " + (task.failure || "Verified");
      for (const step of task.steps) {
        const item = document.createElement("li");
        item.textContent = step.action + " · " + (step.tokens ?? step.inputTokens) + " tokens"; list.append(item);
      }
      details.append(summary,list); el("pack-tasks").append(details);
    }
    el("pack-export").href = pack.tasks ? "/v1/task-audits/"+auditId+"/export" : path+"/export";
  }
  renderDiagnostics(runs);
  const restricted = runs.filter(run => run.denied > 0).length;
  el("access-summary").textContent = report.protocol.startsWith("fixture")
    ? "Controlled fixture loaded locally."
    : "Page reached in " + runs.length + " browser runs." + (restricted
      ? " Resource collection was incomplete in " + restricted + " of those runs under the audit network policy."
      : " The collector recorded no denied resource requests.");
  el("access").hidden = false;
  const findings = report.metrics.filter(m => Number.isFinite(m.normalized) && m.remediation && m.normalized < 100)
    .sort((a,b) => a.normalized - b.normalized).slice(0,3);
  el("priorities").replaceChildren();
  for (const metric of findings) {
    const item = document.createElement("li");
    const name = document.createElement("b");
    name.textContent = (metric.label || metric.id) + " (" + metric.normalized.toFixed(0) + "/100)";
    item.append(name, document.createElement("br"), metric.remediation);
    const evidence=document.createElement("small");
    evidence.textContent="Run measurements: "+metric.values.map(v=>Number.isFinite(v)?v.toFixed(2):metric.status).join(" / ")+" "+metric.unit+" · Good endpoint: "+metric.good+" "+metric.unit;
    item.append(evidence);
    el("priorities").append(item);
  }
  if (!findings.length) {
    const item = document.createElement("li");
    item.textContent = "No improvement flagged by the measured checks.";
    el("priorities").append(item);
  }
  el("version").textContent = report.protocol+" · DOM profile · provisional scores";
  el("scores").replaceChildren();
  for (const [key,label] of [["aps","Agent PageSpeed"],["aws","Agent Webpage"]]) {
    const card = document.createElement("article");
    const score = report.scores[key];
    const applicable = report.metrics.filter(metric => metric.kind === key && metric.status !== "na");
    const measured = applicable.filter(metric => Number.isFinite(metric.normalized));
    const weight = measured.reduce((sum, metric) => sum + metric.weight, 0);
    let displayed = score.value;
    let scope = "Full-page score";
    if (displayed === null) {
      scope = "Insufficient evidence";
      if (weight && score.coverage >= 0.8 && score.reasons?.length === 1 &&
          score.reasons[0] === "Resource collection incomplete") {
        displayed = Math.round(measured.reduce((sum,m) => sum + m.weight*m.normalized,0)/weight);
        scope = "Captured page only";
      }
    }
    const title = document.createElement("h3");
    title.textContent = label;
    const caption = document.createElement("span");
    caption.className = "scope";
    caption.textContent = scope;
    const coverage = document.createElement("small");
    coverage.textContent = Math.round(score.coverage*100)+"% metric coverage";
    const indicator=scoreRing(displayed);
    if (score.value === null && displayed !== null) {
      indicator.classList.add("partial");
      indicator.setAttribute("aria-label","Captured-page estimate "+displayed+" out of 100");
      scope="Captured-page estimate";
      caption.textContent=scope;
    } else if (Number.isFinite(displayed)) {
      caption.textContent=displayed>=90 ? "Good" : displayed>=50 ? "Needs improvement" : "Poor";
    }
    card.append(indicator,title,caption,coverage);
    if (score.value === null) {
      const note = document.createElement("p");
      const missing = applicable.filter(metric => metric.status === "unknown").map(metric => metric.label || metric.id);
      const reasons = (score.reasons || []).map(reason => {
        if (reason === "Coverage below 80%") return "A headline score requires 80% metric coverage.";
        if (reason === "Resource collection incomplete") return "Resource restrictions limited the capture. Full-page score withheld.";
        return reason;
      });
      if (missing.length) reasons.push("Missing measurements include " + missing.join(", ").toLowerCase() + ".");
      note.textContent = reasons.join(" ");
      card.append(note);
    }
    el("scores").append(card);
  }
  const table = document.querySelector("#measurements-table tbody");
  table.replaceChildren();
  for (const metric of report.metrics) {
    const row = table.insertRow();
    row.dataset.kind = metric.kind;
    for (const cell of [metric.label || metric.id,metric.raw === null ? metric.status : metric.raw.toFixed(2)+" "+metric.unit,metric.normalized?.toFixed(1) ?? "—",metric.remediation ?? "—"]) row.insertCell().textContent=cell;
    if (Number.isFinite(metric.normalized)) row.cells[2].className="grade "+grade(metric.normalized);
  }
  filterMetrics();
  el("limitations").textContent=(report.limitations || []).join(". ");
  el("raw").textContent = JSON.stringify(report,null,2);
  el("download").href = path+"/export";
  el("baseline").replaceChildren();
  for (const audit of await api("/v1/audits")) if (audit.status==="completed" && audit.id!==active) el("baseline").append(new Option(audit.url+" · "+audit.id.slice(0,6),audit.id));
  el("compare").disabled = !el("baseline").value;
  el("delta").textContent="";
  el("result").hidden=false;
  el("status").textContent="Analysis complete.";
}

const saved = new URLSearchParams(location.search).get("audit");
if (saved && /^[a-f0-9]{32}$/.test(saved)) {
  showReport(saved).catch(error => { el("status").textContent=error.message; });
}

el("verified-run").addEventListener("click", async event => {
  const button = event.currentTarget;
  const status = el("verified-status");
  const results = el("verified-results");
  const traces = el("verified-traces");
  button.disabled = true;
  results.hidden = traces.hidden = true;
  status.textContent = "Running the scripted fixture...";
  try {
    const {summary, attempts} = await api("/v1/verified-benchmark/demo");
    const labels = {
      "pro-monthly-price":"Find the monthly Pro price",
      "current-refund-policy":"Read the current refund policy",
      "csv-export-docs":"Reach the CSV export documentation"
    };
    const table = document.createElement("table");
    const header = table.createTHead().insertRow();
    for (const label of ["Task", "A: Read more", "B: CSV export documentation"]) {
      const cell = document.createElement("th");
      cell.scope = "col";
      cell.textContent = label;
      header.append(cell);
    }
    const body = table.createTBody();
    for (const [task, group] of [["Overall",summary.byVariant], ...Object.entries(summary.byTask)]) {
      const row = body.insertRow();
      const label = document.createElement("th");
      label.scope = "row";
      label.textContent = labels[task] || task;
      row.append(label);
      for (const variant of ["A","B"]) {
        const {verifiedWithinBudget, scheduled, eligible, outcomes} = group[variant];
        const cell = row.insertCell();
        cell.textContent = verifiedWithinBudget + "/" + scheduled + " verified within budget";
        const reasons = Object.entries(outcomes).filter(([key,count]) => key !== "success" && count > 0);
        if (reasons.length || eligible !== scheduled) {
          const note = document.createElement("small");
          note.textContent = " (" + reasons.map(([key,count]) => count + " " + key.replaceAll("_"," ")).join(", ") +
            (eligible !== scheduled ? "; " + eligible + " eligible" : "") + ")";
          cell.append(note);
        }
      }
    }
    results.replaceChildren(table);
    el("verified-trace-data").textContent = JSON.stringify(attempts,null,2);
    results.hidden = traces.hidden = false;
    status.textContent = summary.pairs + " matched pairs per task. Only the export link label changed.";
  } catch (error) {
    status.textContent = "Benchmark unavailable: " + error.message;
  } finally {
    button.disabled = false;
  }
});
