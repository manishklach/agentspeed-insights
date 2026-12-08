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

def run_docs_task(page):
    """Observe only visible fixture text. Persist the evidence used by the verifier."""
    from fixtures import DOCS_TASK
    sections = page.locator("main section:visible")
    steps = []
    observed = None
    for index, section in enumerate(sections.all()):
        headings = section.locator("h2:visible").all_inner_texts()
        steps.append({"action": "read-section-heading", "sectionIndex": index, "headings": headings})
        if headings == ["SDK v2"]:
            commands = section.locator("code:visible").all_inner_texts()
            steps.append({"action": "read-install-command", "sectionIndex": index, "commands": commands})
            if len(commands) == 1:
                observed = {"section": headings[0], "command": commands[0]}
            break
    passed = observed == DOCS_TASK["groundTruth"]
    return {"pack": "docs-install-fixture.v0.1", "runner": "scripted-docs-reader.v0.1",
            "task": DOCS_TASK, "steps": steps, "observed": observed, "passed": passed,
            "failure": None if passed else ("not-found" if observed is None else "grounding-failed")}
