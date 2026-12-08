"""Capture additional structural checks on the controlled DOM."""
CHECKS = r"""() => {
  const all = selector => Array.from(document.querySelectorAll(selector));
  const ratio = values => values.length ? values.filter(Boolean).length / values.length : null;
  const visible = e => e.checkVisibility() && !e.closest("[inert],[aria-hidden=true]") && e.getClientRects().length > 0;
  const base = location.protocol.startsWith("http") ? document.baseURI : "https://fixtures.invalid/";
  const links = all("a[href]").filter(visible);
  const resolved = links.map(e => {try {return new URL(e.getAttribute("href"), base)} catch {return null}});
  const internal = new Set(resolved.filter(u=>u && u.origin===new URL(base).origin).map(u=>u.href));
  const inputs = all("input:not([type=hidden]),textarea,select").filter(visible);
  const disclosures = all("details,[role=switch],[role=checkbox],[aria-expanded]").filter(visible);
  const blocks = all("script[type='application/ld+json']");
  const records = blocks.map(e=>{try{return {valid:true,item:JSON.parse(e.textContent)}}catch{return {valid:false}}});
  const entities = records.flatMap(r=>r.valid ? [].concat(r.item || []).flatMap(x=>x && x["@graph"] || [x]) : []).filter(x=>x && ["Product","Article","Organization","Event"].includes(x["@type"]));
  const visibleText = (document.body?.innerText || "").replace(/\s+/g," ").toLowerCase();
  const comparable = entities.filter(x=>typeof x.name==="string" && x.name.trim());
  const fields = inputs.map(e=>Boolean(e.labels?.length || e.getAttribute("aria-label")?.trim() || e.getAttribute("aria-labelledby")?.split(/\s+/).some(id=>document.getElementById(id)?.textContent.trim())));
  const errors = all("[aria-invalid=true]").filter(visible);
  const modals = all("dialog[open],[role=dialog][aria-modal=true]").filter(visible);
  const buttons = all("a[href],button,summary,input:not([type=hidden]),select,textarea,[role=button],[role=link],[role=checkbox],[role=switch],[role=tab],[role=combobox],[role=radio],[role=slider],[role=textbox]").filter(visible).filter(e=>!e.matches(":disabled,[aria-disabled=true]"));
  const hit = buttons.map(e=>{const r=e.getBoundingClientRect();const x=r.x+r.width/2,y=r.y+r.height/2;return x<0||y<0||x>=innerWidth||y>=innerHeight ? null : e.contains(document.elementFromPoint(x,y))});
  const landmarks = new Map();
  const linkGroups = links.map(link => {
    const landmark = link.closest("nav,main,aside");
    if (!landmarks.has(landmark)) landmarks.set(landmark, new Map());
    const groups = landmarks.get(landmark);
    const label = link.innerText;
    if (!groups.has(label)) groups.set(label, new Set());
    const targets = groups.get(label);
    targets.add(link.href);
    return targets;
  });
  return {
    markdownAlternates:all('link[rel~="alternate" i][type="text/markdown" i][href]').filter(e=>e.getAttribute("href").trim()).length,
    controlCount:buttons.length,
    structuredCount:blocks.length,
    stateCount:inputs.length+disclosures.length+errors.length,
    recoveryCount:errors.length+modals.length+links.length,
    linkCount:links.length,
    requiredSemantics:ratio(inputs.filter(e=>e.required || e.getAttribute("aria-required")==="true").map(e=>e.required || e.getAttribute("aria-required")==="true")),
    hitTest:ratio(hit.filter(v=>v!==null)),
    uniqueLinks:ratio(linkGroups.map(targets=>targets.size===1)),
    destinations:ratio(resolved.map(u=>u && ["https:","http:"].includes(u.protocol))),
    navigation:internal.size>=5 ? Number(Boolean(document.querySelector("nav,[role=navigation]"))) : null,
    structuredParse:ratio(records.map(r=>r.valid)),
    structuredIdentity:ratio(entities.map(x=>Boolean(x.name || x.identifier))),
    structuredVisibleName:ratio(comparable.map(x=>visibleText.includes(x.name.trim().replace(/\s+/g," ").toLowerCase()))),
    inputLabels:ratio(fields),
    explicitState:ratio(disclosures.map(e=>e.matches("details,[aria-expanded=true],[aria-expanded=false],[aria-checked=true],[aria-checked=false],[aria-checked=mixed]"))),
    errorGuidance:ratio(errors.map(e=>["aria-describedby","aria-errormessage"].some(a=>(e.getAttribute(a)||"").split(/\s+/).some(id=>document.getElementById(id)?.textContent.trim())))),
    dialogDismiss:ratio(modals.map(e=>Array.from(e.querySelectorAll("button")).some(b=>/cancel|close|dismiss/i.test(b.innerText || b.getAttribute("aria-label") || ""))))
  };
}"""
