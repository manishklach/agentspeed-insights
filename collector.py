from product_evidence import Evidence
from task_pack import run_pack
from agent_trace import RunTrace, run_docs_task
from time import monotonic
from playwright.sync_api import sync_playwright
from fixtures import DOCS_FIXTURES, PAGES
from structural import CHECKS

SAMPLE = """() => ({
    text: (document.querySelector('main') || document.body)?.innerText?.trim() || '',
    heading: [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(e=>e.innerText),
    buttons: [...document.querySelectorAll('button')].map(e=>e.innerText)
})"""

ACTIONABLE = """() => Array.from(document.querySelectorAll("a[href],button,input,select,textarea,summary,[role=button]")).some(e=>{
                            if(e.closest("[inert],[aria-hidden=true]") || e.matches(":disabled,[aria-disabled=true]")) return false;
                            const r=e.getBoundingClientRect(), hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
                            return r.width>0 && r.height>0 && e.contains(hit) && Boolean((e.innerText || e.getAttribute("aria-label") || e.labels?.[0]?.innerText || "").trim());
                        })"""


def stable_sample(previous, current):
    if previous["heading"] != current["heading"] or previous["buttons"] != current["buttons"]:
        return False
    before=set(previous["text"].casefold().split())
    after=set(current["text"].casefold().split())
    union=before | after
    return not union or len(before & after) / len(union) >= 0.95

def collect(url: str) -> dict:
    html = PAGES[url]
    runs = []
    with sync_playwright() as driver:
        with driver.chromium.launch(chromium_sandbox=True) as browser:
            for index in range(3):
                context = browser.new_context(offline=True, accept_downloads=False,
                    service_workers="block", viewport={"width":1365,"height":768},
                    locale="en-US", timezone_id="UTC")
                try:
                    page = context.new_page()
                    page.route("**/*", lambda route: route.abort())
                    start = monotonic()
                    trace=RunTrace(index,start)
                    trace.event("navigation-start", mode="offline-fixture")
                    page.set_content(html, timeout=5000)
                    evidence = Evidence(url, start)
                    previous = None
                    first = ready = actionable = None
                    while monotonic() - start < 5:
                        evidence.sample(page)
                        sample = page.evaluate(SAMPLE)
                        stamp = (monotonic() - start) * 1000
                        if actionable is None and page.evaluate(ACTIONABLE):
                            actionable = stamp
                        usable=len(sample["text"]) >= 80 or actionable is not None
                        stable=bool(usable and previous and stable_sample(previous[0],sample))
                        trace.sample(sample,actionable is not None,usable,stable)
                        if usable:
                            if first is None:
                                first = stamp
                            if stable:
                                ready = previous[1]
                                break
                        previous = (sample, stamp) if usable else None
                        page.wait_for_timeout(250)
                    ax = context.new_cdp_session(page).send("Accessibility.getFullAXTree")["nodes"]
                    runs.append(dict(productEvidence=evidence.finish(page),trace=trace.finish(page,ax),first=first, ready=ready, actionable=actionable, sample=sample,
                        checks=page.evaluate(CHECKS), dom=page.content(), title=page.title(), main=page.locator("main").count(),
                        nodes=page.locator("*").count(), ax=ax))
                    if url in DOCS_FIXTURES:
                        runs[-1]["taskTrial"] = run_docs_task(page)
                    if index == 0:
                        pack = run_pack(page, url)
                        if pack:
                            runs[-1]["taskAudit"] = pack
                finally:
                    context.close()
            return dict(url=url, rawHtml=html, chromium=browser.version, runs=runs)
