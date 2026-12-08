const el = id => document.getElementById(id);
let active;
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
});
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
  try { el("delta").textContent=JSON.stringify(await api("/v1/compare?baseline="+el("baseline").value+"&candidate="+active),null,2); }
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
  const seconds = n => (n/1000).toFixed(2)+" s";
  add("Rendered page reader", "First usable content: "+measurement("APS-01", seconds)+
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

async function showReport(auditId) {
  const path = "/v1/audits/"+auditId;
  const report = await api(path+"/report");
  active = auditId;
  showAgentReading(report);
  const runs = report.observation?.runs || [];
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
    const value = document.createElement("strong");
    const score = report.scores[key];
    const applicable = report.metrics.filter(metric => metric.kind === key && metric.status !== "na");
    const measured = applicable.filter(metric => Number.isFinite(metric.normalized));
    const weight = measured.reduce((sum, metric) => sum + metric.weight, 0);
    card.append(label);
    if (score.value !== null) {
      value.textContent = score.value + " / 100";
    } else if (weight && score.coverage >= 0.8 && score.reasons?.length === 1 &&
               score.reasons[0] === "Resource collection incomplete") {
      const observed = measured.reduce((sum, metric) => sum + metric.weight * metric.normalized, 0) / weight;
      card.append(document.createElement("br"), "Captured page only");
      value.textContent = Math.round(observed) + " / 100";
    } else {
      value.textContent = "Insufficient evidence";
    }
    card.append(value);
    const shownScore = parseInt(value.textContent,10);
    if (Number.isFinite(shownScore)) {
      const gauge=document.createElement("meter");
      gauge.min=0; gauge.max=100; gauge.low=50; gauge.high=90; gauge.optimum=100;
      gauge.value=shownScore;
      gauge.setAttribute("aria-label",label+" score displayed");
      card.append(gauge);
    }
    card.append(Math.round(score.coverage*100)+"% of applicable metric weight scored");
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
  const table = document.querySelector("tbody");
  table.replaceChildren();
  for (const metric of report.metrics) {
    const row = table.insertRow();
    for (const cell of [metric.label || metric.id,metric.raw === null ? metric.status : metric.raw.toFixed(2)+" "+metric.unit,metric.normalized?.toFixed(1) ?? "—",metric.remediation ?? "—"]) row.insertCell().textContent=cell;
  }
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
