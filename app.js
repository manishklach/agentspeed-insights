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
document.querySelector("form").onsubmit = async event => {
  event.preventDefault();
  const button = event.target.querySelector("button");
  button.disabled = true;
  el("result").hidden = true;
  el("status").textContent = "Collecting three cold browser runs…";
  try {
    const {auditId} = await api("/v1/audits",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({url:el("url").value})});
    const path = "/v1/audits/"+auditId;
    let state;
    do {
      await new Promise(resolve => setTimeout(resolve,500));
      state = (await api(path)).status;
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




async function showReport(auditId) {
  const path = "/v1/audits/"+auditId;
  const report = await api(path+"/report");
  active = auditId;
  el("version").textContent = report.protocol+" · DOM profile · provisional scores";
  el("scores").replaceChildren();
  for (const [key,label] of [["aps","Agent PageSpeed"],["aws","Agent Webpage"]]) {
    const card = document.createElement("article");
    const value = document.createElement("strong");
    value.textContent = report.scores[key].value ?? "Unavailable";
    card.append(label,value,Math.round(report.scores[key].coverage*100)+"% coverage");
    for (const reason of report.scores[key].reasons || []) {
      const note=document.createElement("p");
      note.textContent=reason;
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
