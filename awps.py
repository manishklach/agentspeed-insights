"""Provisional AWPS dimension aggregation for controlled fixture runs."""
from collections import Counter
from html.parser import HTMLParser
import re
from statistics import mean, median

SPEC = {
    "APS-01": (15,500,5000), "APS-02": (20,1000,8000), "APS-03": (15,1000,8000),
    "APS-04": (20,120,1000), "APS-05": (10,100,3000), "APS-06": (10,1,0),
    "APS-07": (10,100,2000), "AWS-01": (20,1,0), "AWS-02": (10,1,0),
    "AWS-03": (15,1,0), "AWS-04": (20,1,0), "AWS-05": (10,1,0),
    "AWS-06": (15,1,0), "AWS-07": (10,1,0)
}
TOKENIZER = "unicode-word-punctuation-v1"
def tokens(text):
    return re.findall(r"\w+|[^\w\s]", text.casefold())

class InitialText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
        self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style","head","title"): self.skip+=1
    def handle_endtag(self,tag):
        if tag in ("script","style","head","title"): self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip: self.parts.append(data)

def applicable(values):
    known=[v for v in values if v is not None]
    return mean(known) if known else None

def dimensions(run, initial):
    checks=run["checks"]
    ax=[node for node in run["ax"] if not node["ignored"]]
    def names(role):
        return [n.get("name",{}).get("value","").strip() for n in ax if n["role"]["value"]==role]
    buttons=[name for role in ("button","link","checkbox","radio","textbox","combobox","slider","tab","switch","DisclosureTriangle") for name in names(role)]
    links=names("link")
    generic={"here","more","link","click here","read more"}
    useful=tokens(run["sample"]["text"])
    canonical=" ".join(n["role"]["value"]+" "+n.get("name",{}).get("value","") for n in ax)
    raw=InitialText()
    raw.feed(initial)
    overlap=Counter(tokens(" ".join(raw.parts))) & Counter(useful)
    levels=[int(n["value"]["value"]) for h in ax if h["role"]["value"]=="heading" for n in h.get("properties",[]) if n["name"]=="level"]
    headings=names("heading")
    return {
        "APS-01":run["first"], "APS-02":run["ready"], "APS-03":run.get("actionable"),
        "APS-04":100*len(tokens(canonical))/len(useful) if useful else None,
        "APS-05":None, "APS-06":sum(overlap.values())/len(useful) if useful else None,
        "APS-07":None,
        "AWS-01":mean([bool(run["title"].strip()), bool(run["main"]), bool(headings) and all(headings) and all(b<=a+1 for a,b in zip(levels,levels[1:])),len(run["sample"]["text"])>=80 or any(buttons)]),
        "AWS-02":applicable([checks["destinations"],checks["navigation"]]),
        "AWS-03":applicable([applicable([bool(x) for x in links]), applicable([bool(x) and x.casefold() not in generic for x in links]),checks.get("uniqueLinks")]),
        "AWS-04":applicable([applicable([bool(x) for x in buttons]),checks.get("hitTest")]),
        "AWS-05":applicable([checks["structuredParse"],checks["structuredIdentity"],checks["structuredVisibleName"]]),
        "AWS-06":applicable([checks["inputLabels"],checks["explicitState"],checks.get("requiredSemantics"),checks["errorGuidance"]]),
        "AWS-07":applicable([checks["errorGuidance"],checks["dialogDismiss"],checks.get("uniqueLinks")]),
    }

def diagnostics(observation):
    measured=[dimensions(run,observation["rawHtml"]) for run in observation["runs"]]
    result={}
    for key,(weight,good,poor) in SPEC.items():
        values=[run[key] for run in measured]
        value=median(values) if values and None not in values else None
        result[key]=dict(values=values,median=value,weight=weight,good=good,poor=poor,
                         normalized=100*max(0,min(1,(value-poor)/(good-poor))) if value is not None else None)
    return {"version":"awps-fixture-diagnostics-0.1","tokenizer":TOKENIZER,
            "representation":"AX role and name traversal","metrics":result}

