"""Bounded, content-free execution traces for an instrumented browser reader."""
from collections import Counter
from time import monotonic
from uuid import uuid4


class RunTrace:
    def __init__(self, index, start):
        self.index = index
        self.start = start
        self.events = []
        self.dropped = Counter()
        self.identifier = uuid4().hex

    def event(self, kind, **data):
        # Keep room for decisions and terminal evidence on resource-heavy pages.
        if kind == "resource" and len(self.events) >= 160:
            self.dropped[kind] += 1
            return
        self.events.append(dict(seq=len(self.events), elapsedMs=round((monotonic()-self.start)*1000, 2),
                                kind=kind, data=data))

    def sample(self, observation, actionable, usable, stable):
        self.event("sample", textChars=len(observation["text"]), headings=len(observation["heading"]),
                   buttons=len(observation["buttons"]), actionable=actionable, usable=usable, stable=stable)

    def finish(self, page, ax):
        candidates = []
        for node in ax:
            if node["ignored"] or node["role"]["value"] != "heading":
                continue
            if any(p["name"] == "level" and p["value"]["value"] == 1 for p in node.get("properties", [])):
                candidates.append(node)
        self.event("observe", representation="accessibility-tree", nodes=len(ax), levelOneHeadings=len(candidates))
        chosen = candidates[0] if candidates else None
        answer = chosen.get("name", {}).get("value", "") if chosen else ""
        self.event("select", strategy="first-level-one-heading", selected=chosen is not None,
                   backendNodeId=chosen.get("backendDOMNodeId") if chosen else None, answerChars=len(answer))
        expected = page.locator("h1:visible").all_inner_texts()
        def normalized(value):
            return " ".join(value.split())
        if len(expected) != 1 or not normalized(expected[0]):
            outcome = "unscorable"
        else:
            outcome = "passed" if normalized(answer) == normalized(expected[0]) else "failed"
        self.event("verify", oracle="single-visible-html-h1", visibleH1Count=len(expected), outcome=outcome)
        return dict(schema="agentspeed.run-trace.v1", traceId=self.identifier, runIndex=self.index,
                    actor="deterministic-ax-reader.v1", task="read-level-one-heading.v1",
                    outcome=outcome, clock="monotonic-ms-from-run-start", events=self.events,
                    droppedEvents=dict(self.dropped))
