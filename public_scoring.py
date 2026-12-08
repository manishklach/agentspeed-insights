"""Robust per-metric applicability and normalization for brokered reports."""
from statistics import median
from awps import SPEC
from rules import RULES

VERSION = "brokered-dom-experimental-0.2"
UNITS = {"APS-01":"ms","APS-02":"ms","APS-03":"ms","APS-04":"tokens/100",
         "APS-05":"KiB","APS-06":"ratio","APS-07":"ms"}
DENOMINATORS = {"AWS-03":"linkCount","AWS-04":"controlCount","AWS-05":"structuredCount",
                "AWS-06":"stateCount","AWS-07":"recoveryCount"}

def metric(key,runs):
    weight,good,poor=SPEC[key]
    values=[run["values"][key] for run in runs]
    raw=median(values) if len(values)==3 and None not in values else None
    status="measured" if raw is not None else "unknown"
    reason=None
    denominator=DENOMINATORS.get(key)
    if key=="APS-07":
        status,reason="na","No authorized interaction in the public protocol"
    elif denominator and runs and all(r["checks"][denominator]==0 for r in runs):
        status,reason="na","No applicable elements observed"
    elif key=="APS-03" and runs and all(r["buttonCount"]==0 for r in runs):
        status,reason="na","No interactive candidates observed"
    elif key in ("APS-01","APS-02") and len(runs)==3 and all(v is None for v in values):
        status,reason="censored","Readiness deadline elapsed in all three runs"
    elif status=="unknown":
        reason="Insufficient comparable observations"
    normalized=None
    if status=="measured":
        normalized=100*max(0,min(1,(raw-poor)/(good-poor)))
    elif status=="censored":
        normalized=0
    label,advice=RULES[key]
    return dict(id=key,kind=key[:3].lower(),weight=weight,raw=raw,normalized=normalized,
                values=values,status=status,reason=reason,good=good,poor=poor,
                unit=UNITS.get(key,"ratio"),label=label,
                remediation=advice if normalized is not None and normalized<100 else None)

def report(runs,chromium):
    metrics=[metric(key,runs) for key in SPEC]
    scores={}
    for kind in ("aps","aws"):
        applicable=[m for m in metrics if m["kind"]==kind and m["status"]!="na"]
        known=[m for m in applicable if m["normalized"] is not None]
        weight=sum(m["weight"] for m in known)
        total=sum(m["weight"] for m in applicable)
        coverage=weight/total if total else 0
        reasons=[]
        if coverage<0.8: reasons.append("Coverage below 80%")
        if any(r["denied"] for r in runs): reasons.append("Resource collection incomplete")
        critical=("APS-01","APS-02") if kind=="aps" else ("AWS-01",)
        if any(m["status"]=="unknown" for m in metrics if m["id"] in critical):
            reasons.append("Critical observation unavailable")
        scores[kind]=dict(coverage=coverage,value=None if reasons else
                          round(sum(m["weight"]*m["normalized"] for m in known)/weight),reasons=reasons)
    return dict(protocol=VERSION,profile="dom",scores=scores,metrics=metrics,
                observation=dict(chromium=chromium,runs=runs),limitations=[
                    "Only same-origin GET resources are eligible",
                    "Transfer counts completed HTTP responses through readiness",
                    "Structural checks and token estimates are provisional",
                    "The report retains numeric diagnostics for public pages"])
