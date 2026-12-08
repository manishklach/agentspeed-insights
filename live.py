"""Render an eligible document with read-only resources supplied by the host broker.

The renderer has no network device other than loopback. All resource bytes enter
through stdin. The worker emits numeric diagnostics only for public inputs.
"""
import base64
import json
import sys
from agent_trace import RunTrace
from time import monotonic
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from awps import dimensions, SPEC
from collector import SAMPLE
from structural import CHECKS
from statistics import median
from public_scoring import report

def exchange(url,kind):
    print(json.dumps({"request":url,"resourceType":kind}),flush=True)
    reply=json.loads(sys.stdin.buffer.readline(9_000_000))
    if "body" not in reply: raise ValueError("Resource blocked")
    return reply["url"],reply["media"],reply.get("headers",{}),reply.get("wireBytes"),base64.b64decode(reply["body"],validate=True)

def live(url):
    def origin(value):
        parsed=urlsplit(value)
        return parsed.scheme, parsed.hostname, parsed.port or (443 if parsed.scheme=="https" else 80)
    runs=[]
    with sync_playwright() as driver:
        with driver.chromium.launch(chromium_sandbox=True) as browser:
            for index in range(3):
                with browser.new_context(viewport={"width":1365,"height":768}, locale="en-US",
                        timezone_id="UTC",service_workers="block",accept_downloads=False) as context:
                    page=context.new_page()
                    cdp=context.new_cdp_session(page)
                    cdp.send("Performance.enable")
                    cdp.send("Emulation.setCPUThrottlingRate",{"rate":4})
                    initial={"html":None,"bytes":0,"wire":0,"denied":0}
                    start=monotonic()
                    trace=RunTrace(index,start)
                    trace.event("navigation-start", mode="brokered")
                    document=exchange(url,"document")
                    final_url=document[0]
                    trace.event("document-received", redirected=final_url!=url, bodyBytes=len(document[-1]))
                    target_origin=origin(final_url)
                    url=final_url
                    def route_request(route):
                        nonlocal document
                        req=route.request
                        try:
                            if origin(req.url)!=target_origin:
                                raise ValueError
                            if req.method!="GET" or req.resource_type not in ("document","stylesheet","script","image","font","xhr","fetch"):
                                raise ValueError
                            if req.is_navigation_request() and (req.frame!=page.main_frame or initial["html"] is not None):
                                raise ValueError
                            if req.is_navigation_request() and document is not None:
                                final,media,headers,wire_bytes,body=document
                                document=None
                            else:
                                final,media,headers,wire_bytes,body=exchange(req.url,req.resource_type)
                            if final!=req.url: raise ValueError
                            if req.is_navigation_request():
                                if media!="text/html": raise ValueError
                                initial["html"]=body.decode("utf-8","replace")
                            initial["bytes"]+=len(body)
                            initial["wire"]=initial["wire"]+wire_bytes if initial["wire"] is not None and wire_bytes is not None else None
                            trace.event("resource", resourceType=req.resource_type, decision="allowed", bodyBytes=len(body))
                            route.fulfill(status=200,headers=headers or {"Content-Type":media},body=body)
                        except (ValueError,KeyError):
                            trace.event("resource", resourceType=req.resource_type, decision="blocked", sameOrigin=origin(req.url)==target_origin)
                            initial["denied"]+=1
                            route.abort()
                    context.route("**/*",route_request)
                    context.route_web_socket("**/*",lambda ws:ws.close())
                    page.goto(final_url,wait_until="commit",timeout=20000)
                    if initial["html"] is None: raise ValueError("Document unavailable")
                    first=ready=action=None
                    previous=None
                    total_at_ready=wire_at_ready=None
                    while monotonic()-start<20:
                        if page.locator("*").count()>100000: raise ValueError("DOM budget")
                        sample=page.evaluate(SAMPLE)
                        now=(monotonic()-start)*1000
                        if action is None and page.evaluate("""() => Array.from(document.querySelectorAll("a[href],button,input,select,textarea,summary,[role=button]")).some(e=>{
                            if(e.closest("[inert],[aria-hidden=true]") || e.matches(":disabled,[aria-disabled=true]")) return false;
                            const r=e.getBoundingClientRect(), hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
                            return r.width>0 && r.height>0 && e.contains(hit) && Boolean((e.innerText || e.getAttribute("aria-label") || e.labels?.[0]?.innerText || "").trim());
                        })"""):
                            action=now
                        usable=len(sample["text"])>=80 or action is not None
                        trace.sample(sample,action is not None,usable,bool(usable and previous and sample==previous[0]))
                        if usable:
                            if first is None: first=now
                            if previous and sample==previous[0]:
                                ready,total_at_ready,wire_at_ready=previous[1:]
                                break
                            previous=(sample,now,initial["bytes"],initial["wire"])
                        else: previous=None
                        page.wait_for_timeout(250)
                    ax=cdp.send("Accessibility.getFullAXTree")["nodes"]
                    run=dict(first=first,ready=ready,actionable=action,sample=sample,ax=ax,
                            checks=page.evaluate(CHECKS),main=page.locator("main,[role=main]").count(),title=page.title())
                    values=dimensions(run,initial["html"])
                    values["APS-05"]=wire_at_ready/1024 if wire_at_ready is not None else None
                    timings=page.evaluate("""() => {
                        const nav=performance.getEntriesByType("navigation")[0];
                        const paint=performance.getEntriesByName("first-contentful-paint","paint")[0];
                        return {fcpMs:paint?.startTime ?? null,
                            domReadyMs:nav?.domContentLoadedEventEnd || null};
                    }""")
                    counters={m["name"]:m["value"] for m in cdp.send("Performance.getMetrics")["metrics"]}
                    for source,key in (("ScriptDuration","scriptMs"),("TaskDuration","taskMs")):
                        timings[key]=1000*counters[source] if source in counters else None
                    runs.append(dict(trace=trace.finish(page,ax),labPerformance=timings,values=values,bodyBytesAtReady=total_at_ready,denied=initial["denied"],
                                     checks=run["checks"],buttonCount=run["checks"]["controlCount"]))
            version=browser.version
    return report(runs,version)
