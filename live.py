"""Render an eligible document with read-only resources supplied by the host broker.

The renderer has no network device other than loopback. All resource bytes enter
through stdin. The worker emits numeric diagnostics only for public inputs.
"""
import base64
import json
import sys
from time import monotonic
from playwright.sync_api import sync_playwright
from awps import dimensions, SPEC
from collector import SAMPLE
from structural import CHECKS
from statistics import median

def exchange(url,kind):
    print(json.dumps({"request":url,"resourceType":kind}),flush=True)
    reply=json.loads(sys.stdin.buffer.readline(3_000_000))
    if "body" not in reply: raise ValueError("Resource blocked")
    return reply["url"],reply["media"],base64.b64decode(reply["body"],validate=True)

def live(url):
    runs=[]
    with sync_playwright() as driver:
        with driver.chromium.launch(chromium_sandbox=True) as browser:
            for _ in range(3):
                with browser.new_context(viewport={"width":1365,"height":768}, locale="en-US",
                        timezone_id="UTC",service_workers="block",accept_downloads=False) as context:
                    page=context.new_page()
                    cdp=context.new_cdp_session(page)
                    cdp.send("Emulation.setCPUThrottlingRate",{"rate":4})
                    initial={"html":None,"bytes":0,"denied":0}
                    def route_request(route):
                        req=route.request
                        try:
                            if req.method!="GET" or req.resource_type not in ("document","stylesheet","script","image","font","xhr","fetch"):
                                raise ValueError
                            if req.is_navigation_request() and (req.frame!=page.main_frame or initial["html"] is not None):
                                raise ValueError
                            final,media,body=exchange(req.url,req.resource_type)
                            if final!=req.url: raise ValueError
                            if req.is_navigation_request():
                                if media!="text/html": raise ValueError
                                initial["html"]=body.decode("utf-8","replace")
                            initial["bytes"]+=len(body)
                            route.fulfill(status=200,content_type=media,body=body)
                        except (ValueError,KeyError):
                            initial["denied"]+=1
                            route.abort()
                    context.route("**/*",route_request)
                    context.route_web_socket("**/*",lambda ws:ws.close())
                    start=monotonic()
                    page.goto(url,wait_until="commit",timeout=20000)
                    if initial["html"] is None: raise ValueError("Document unavailable")
                    first=ready=action=None
                    previous=None
                    total_at_ready=None
                    while monotonic()-start<20:
                        if page.locator("*").count()>100000: raise ValueError("DOM budget")
                        sample=page.evaluate(SAMPLE)
                        now=(monotonic()-start)*1000
                        if action is None and any(label.strip() for label in sample["buttons"]) and page.evaluate(CHECKS)["hitTest"]==1:
                            action=now
                        if len(sample["text"])>=80 or action is not None:
                            if first is None: first=now
                            if previous and sample==previous[0]:
                                ready,total_at_ready=previous[1:]
                                break
                            previous=(sample,now,initial["bytes"])
                        else: previous=None
                        page.wait_for_timeout(250)
                    ax=cdp.send("Accessibility.getFullAXTree")["nodes"]
                    run=dict(first=first,ready=ready,actionable=action,sample=sample,ax=ax,
                            checks=page.evaluate(CHECKS),main=page.locator("main,[role=main]").count(),title=page.title())
                    values=dimensions(run,initial["html"])
                    # Broker body bytes exclude HTTP headers. Expose this separately.
                    runs.append(dict(values=values,bodyBytesAtReady=total_at_ready,denied=initial["denied"],
                                     buttonCount=len(sample["buttons"])))
            version=browser.version
    metrics=[]
    for key,(weight,good,poor) in SPEC.items():
        values=[r["values"][key] for r in runs]
        raw=median(values) if None not in values else None
        status="measured" if raw is not None else "unknown"
        if key=="APS-07" or (key=="APS-03" and all(r["buttonCount"]==0 for r in runs)): status="na"
        if key in ("APS-01","APS-02") and all(v is None for v in values): status="censored"
        norm=100*max(0,min(1,(raw-poor)/(good-poor))) if raw is not None else (0 if status=="censored" else None)
        metrics.append(dict(id=key,kind=key[:3].lower(),weight=weight,raw=raw,normalized=norm,values=values,status=status,
                            good=good,poor=poor,unit="ms" if key in ("APS-01","APS-02","APS-03","APS-07") else
                            ("KiB" if key=="APS-05" else "tokens/100" if key=="APS-04" else "ratio"),remediation=None))
    scores={}
    for kind in ("aps","aws"):
        applicable=[m for m in metrics if m["kind"]==kind and m["status"]!="na"]
        known=[m for m in applicable if m["normalized"] is not None]
        weight=sum(m["weight"] for m in known)
        coverage=weight/sum(m["weight"] for m in applicable)
        scores[kind]=dict(coverage=coverage,value=round(sum(m["weight"]*m["normalized"] for m in known)/weight)
            if coverage>=0.8 and all(r["denied"]==0 for r in runs) else None)
    return dict(protocol="brokered-dom-experimental-0.1",profile="dom",scores=scores,metrics=metrics,
                observation=dict(chromium=version,runs=runs),limitations=["Same-origin GET resources only",
                "Network transfer at readiness unmeasured","Partial atomic checks","No raw public content retained"])
