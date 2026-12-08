"""Versioned, deterministic task packs. Only the offline fixture policy can act."""
import re
from statistics import median
from time import monotonic
from playwright.sync_api import TimeoutError as BrowserTimeout
from fixtures import CORE_URL

PUBLIC_URL = "https://example.com/"
PRICE = {"version": "illustrative-v1", "inputPerMTok": 3, "outputPerMTok": 15, "perToolCall": .001}
BUCKETS = ("answer", "navigation", "boilerplate", "context", "repeated", "error", "other")
# Task ID, operation, instrument targets, independent oracle selectors, expected answer.
CORE = (
    ("opening-time", "fact", ["Opening time"], ["#hours"], "09:00"),
    ("refund-window", "fact", ["Refund window"], ["#refund"], "30 days"),
    ("support-email", "fact", ["Support email"], ["#email"], "help@example.invalid"),
    ("cheaper-plan", "compare", ["Basic price", "Pro price"], ["#basic", "#pro"], "Basic"),
    ("reach-support", "navigate", ["Support"], ["#support"], "#support"),
    ("reach-privacy", "navigate", ["Privacy"], ["#privacy"], "#privacy"),
    ("open-install-help", "expand", ["Installation help"], ["#install"], "Install the SDK"),
    ("recover-search", "recover", ["instal", "install"], ["#response"], "Installation guide"),
)
PUBLIC = (("document-title", "title", [], ["head > title"], "Example Domain"),)
METRICS = [
    ("TSK-01",40,1,0), ("TSK-02",15,1,0), ("TSK-03",15,1,0), ("TSK-04",15,1,0),
    ("EFF-01",25,3,15), ("EFF-02",25,2000,30000), ("EFF-03",15,5000,60000),
    ("EFF-04",15,.60,.10), ("EFF-05",10,.02,.50), ("EFF-06",10,10,120),
]


def tokens(value):
    return re.findall(r"\w+|[^\w\s]", value, re.UNICODE)


def trial(page, url, definition):
    task_id, operation, targets, selectors, expected = definition
    steps = []
    seen = set()
    waterfall = dict.fromkeys(BUCKETS, 0)
    start = monotonic()
    answer = None
    first_hit = None
    recovered = False
    evidence = []
    failure = None

    def observe(action, text="", bucket="context"):
        nonlocal first_hit
        words = tokens(text)
        before = sum(waterfall.values())
        category = "repeated" if text and text in seen else bucket
        waterfall[category] += len(words)
        seen.add(text)
        if bucket == "answer" and first_hit is None:
            first_hit = before
        steps.append({"action": action, "bucket": category, "tokens": len(words)})

    try:
        if operation in ("fact", "compare"):
            values = []
            for label in targets:
                row = page.get_by_text(label, exact=True).locator("xpath=following-sibling::dd[1]")
                value = row.inner_text(timeout=1000)
                values.append(value)
                observe("read " + label, value, "answer")
            answer = values[0] if operation == "fact" else min(zip(map(float, values), ["Basic","Pro"]))[1]
        elif operation == "title":
            answer = page.title()
            observe("read document title", answer, "answer" if answer == expected else "other")
        elif operation == "navigate":
            page.get_by_role("link", name=targets[0], exact=True).click(timeout=1000)
            observe("follow " + targets[0], targets[0], "navigation")
            answer = page.evaluate("location.hash")
            observe("read destination", answer, "answer")
        elif operation == "expand":
            page.get_by_text(targets[0], exact=True).click(timeout=1000)
            observe("expand installation help", targets[0], "navigation")
            answer = page.locator("details[open] p:visible").inner_text(timeout=1000)
            observe("read disclosure", answer, "answer")
        elif operation == "recover":
            for term in targets:
                page.get_by_label("Search docs").fill(term, timeout=1000)
                observe("enter " + term)
                page.get_by_role("button", name="Search", exact=True).click(timeout=1000)
                observe("search")
                answer = page.get_by_role("paragraph").filter(has_text=re.compile("No results|Installation guide")).inner_text(timeout=1000)
                hit_error = answer.startswith("No results")
                observe("read search response", answer, "error" if hit_error else "answer")
                if not hit_error:
                    break
                if "Try install" not in answer:
                    break
                recovered = True
        for selector in selectors:
            match = page.locator(selector if operation == "title" else selector + ":visible")
            if match.count() == 1:
                evidence.append(match.text_content(timeout=1000) if operation == "title" else match.inner_text(timeout=1000))
        verified = (evidence == values == ["10", "20"] if operation == "compare" else
                    evidence == targets if operation == "navigate" else evidence == [expected])
        if answer != expected or not verified:
            failure = "grounding-failed"
    except BrowserTimeout:
        failure = "not-found"
    elapsed = monotonic() - start
    count = sum(waterfall.values())
    # Public reports retain counts and verified authored literals only.
    return dict(taskId=task_id, operation=operation, expected=expected, url=url,
                selectors=selectors, evidence=evidence if url == CORE_URL or not failure else [],
                passed=failure is None, failure=failure, steps=steps, recovered=recovered,
                tokenWaterfall=waterfall, tokens=count, firstAnswerTokens=first_hit,
                outputTokens=len(tokens(answer or "")), wallSeconds=elapsed)


def run_pack(page, url):
    if url not in (CORE_URL, PUBLIC_URL):
        return None
    core = url == CORE_URL
    tasks = []
    for definition in CORE if core else PUBLIC:
        if core:
            # Fresh offline document per task prevents state leakage.
            from fixtures import PAGES
            page.goto("about:blank")
            page.set_content(PAGES[url])
        tasks.append(trial(page, url, definition))
    successful = [t for t in tasks if t["passed"]]
    errors = [t for t in tasks if any(s["bucket"] == "error" for s in t["steps"])]
    def middle(fn):
        return median(fn(t) for t in successful) if successful else None
    raw = [len(successful)/len(tasks), sum(not t["recovered"] for t in successful)/len(tasks),
           sum(t["passed"] for t in errors)/len(errors) if errors else None,
           1 if successful else None, middle(lambda t: len(t["steps"])),
           middle(lambda t: t["firstAnswerTokens"]), middle(lambda t: t["tokens"]),
           middle(lambda t: t["tokenWaterfall"]["answer"]/max(1,t["tokens"])),
           middle(lambda t: (PRICE["inputPerMTok"]*t["tokens"] + PRICE["outputPerMTok"]*t["outputTokens"])/1e6
                  + len(t["steps"])*PRICE["perToolCall"]),
           middle(lambda t: t["wallSeconds"])]
    metrics = []
    for (identifier, weight, good, poor), value in zip(METRICS, raw):
        normalized = None if value is None else 100*max(0,min(1,(value-poor)/(good-poor)))
        metrics.append(dict(id=identifier, raw=value, normalized=normalized, weight=weight))
    scores = {}
    for name, group in (("ATS",metrics[:4]), ("AE",metrics[4:])):
        applicable = [m for m in group if m["id"] != "TSK-03" or errors]
        measured = [m for m in applicable if m["raw"] is not None]
        weight = sum(m["weight"] for m in measured)
        coverage = weight/sum(m["weight"] for m in applicable)
        scores[name] = dict(coverage=coverage, value=round(sum(m["normalized"]*m["weight"] for m in measured)/weight)
                            if core and coverage >= .8 else None)
    return dict(pack="core-fixture.v0.1" if core else "example-title.v0.1", policy="scripted.v0.1",
                tokenizer="unicode-word-punctuation-v1", priceTable=PRICE, provisional=True,
                groundTruthCheckedAt="2026-12-08", completed=len(successful), tasks=tasks,
                scores=scores, metrics=metrics, tokenWaterfall={b:sum(t["tokenWaterfall"][b] for t in tasks) for b in BUCKETS})
