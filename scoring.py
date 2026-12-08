from statistics import median
from awps import diagnostics

VERSION = "fixture-dom-0.1"
REGISTRY = {
    "usable": ("aps", 15, 500, 5000, "ms", "Render the main text earlier."),
    "stable": ("aps", 20, 1000, 8000, "ms", "Reduce delayed replacement of main content."),
    "nodes": ("aps", 10, 40, 800, "elements", "Remove redundant wrapper elements."),
    "structure": ("aws", 20, 1, 0, "ratio", "Provide a title, main landmark and heading."),
    "buttonNames": ("aws", 20, 1, 0, "ratio", "Give the indicated button an accessible name."),
}

def measure(run: dict) -> dict:
    buttons = [n for n in run["ax"] if not n["ignored"] and n["role"]["value"] == "button"]
    names = [n.get("name", {}).get("value","").strip() for n in buttons]
    structure = [bool(run["title"].strip()), bool(run["main"]), any(run["sample"]["heading"])]
    return {"usable":run["first"], "stable":run["ready"], "nodes":run["nodes"],
            "structure":sum(structure)/3, "buttonNames":sum(map(bool,names))/len(names) if names else None}

def score(observation: dict) -> dict:
    runs = [measure(run) for run in observation["runs"]]
    metrics = []
    for key,(kind,weight,good,poor,unit,fix) in REGISTRY.items():
        values = [r[key] for r in runs]
        status = "measured"
        if not values or any(v is None for v in values):
            status = "unknown"
            if values and all(v is None for v in values):
                status = "na" if key == "buttonNames" else "censored"
        raw = median(values) if status == "measured" else None
        normalized = 100*max(0,min(1,(raw-poor)/(good-poor))) if raw is not None else (0 if status=="censored" else None)
        metrics.append(dict(id=key,kind=kind,status=status,raw=raw,values=values,unit=unit,
            normalized=normalized,weight=weight,good=good,poor=poor,
            remediation=fix if normalized is not None and normalized<100 else None))
    scores = {}
    for kind in ("aps","aws"):
        applicable = [m for m in metrics if m["kind"]==kind and m["status"]!="na"]
        known = [m for m in applicable if m["normalized"] is not None]
        weight = sum(m["weight"] for m in known)
        coverage = weight / sum(m["weight"] for m in applicable)
        scores[kind] = dict(value=round(sum(m["normalized"]*m["weight"] for m in known)/weight)
            if coverage>=0.8 else None,coverage=coverage)
    return dict(awpsDiagnostics=diagnostics(observation) if observation["runs"] and all("checks" in r for r in observation["runs"]) else None,structuralDiagnostics=[r.get("checks", {}) for r in observation["runs"]],protocol=VERSION,profile="dom",scores=scores,metrics=metrics,observation=observation)


