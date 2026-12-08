import re
from agent_trace import RunTrace
from time import monotonic
from playwright.sync_api import sync_playwright
from fixtures import PAGES
from structural import CHECKS

SAMPLE = """() => ({
    text: (document.querySelector('main') || document.body)?.innerText?.trim() || '',
    heading: [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(e=>e.innerText),
    buttons: [...document.querySelectorAll('button')].map(e=>e.innerText)
})"""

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
                    previous = None
                    first = ready = actionable = None
                    while monotonic() - start < 5:
                        sample = page.evaluate(SAMPLE)
                        stamp = (monotonic() - start) * 1000
                        if actionable is None and page.get_by_role("button", name=re.compile(r".+")).count():
                            if page.evaluate(CHECKS)["hitTest"] == 1:
                                actionable = stamp
                        usable=len(sample["text"]) >= 80
                        trace.sample(sample,actionable is not None,usable,bool(usable and previous and previous[0]==sample))
                        if usable:
                            if first is None:
                                first = stamp
                            if previous and previous[0] == sample:
                                ready = previous[1]
                                break
                        previous = (sample, stamp)
                        page.wait_for_timeout(250)
                    ax = context.new_cdp_session(page).send("Accessibility.getFullAXTree")["nodes"]
                    runs.append(dict(trace=trace.finish(page,ax),first=first, ready=ready, actionable=actionable, sample=sample,
                        checks=page.evaluate(CHECKS), dom=page.content(), title=page.title(), main=page.locator("main").count(),
                        nodes=page.locator("*").count(), ax=ax))
                finally:
                    context.close()
            return dict(url=url, rawHtml=html, chromium=browser.version, runs=runs)
