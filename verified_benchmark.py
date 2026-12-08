"""Versioned verified-task benchmark for a synthetic site. Standard library only."""
import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
from statistics import median
from time import monotonic_ns

from verified_fixture import FIXTURE_VERSION, HOME, PAGES, START_PATH, VARIANTS, observe

SCHEMA = "agentspeed.verified-attempt.v1"
SUITE = "verified-tasks.v0.1"
ACTOR = "scripted-html-reader.v1"
VERIFIER = "typed-fixture-verifier.v1"
PROFILE = "in-memory-html-no-browser.v1"
TASKS = {
    "pro-monthly-price": "What is the monthly price of Pro? Give amount, currency, and billing cadence.",
    "current-refund-policy": "What is the current refund policy? Give the deadline and payment method.",
    "csv-export-docs": "Navigate to the CSV export documentation.",
}
# Gold is independently authored here, never passed to the actor.
GOLD = {
    "pro-monthly-price": ({"cents": 2900, "currency": "USD", "cadence": "month"}, "/pricing",
                          "Pro costs USD 29.00 per month."),
    "current-refund-policy": ({"days": 30, "method": "original payment method"}, "/refunds",
                              "Current: request a refund within 30 days; original payment method."),
    "csv-export-docs": ({"path": "/docs/export/csv", "heading": "Export CSV"}, "/docs/export/csv", "Export CSV"),
}
ERRORS = ("incorrect", "ungrounded", "timeout", "budget_exhausted", "access_blocked",
          "oracle_unavailable", "runner_error")
VOCABULARY = {
    "price": "pricing", "pricing": "pricing", "refund": "refund", "csv": "csv",
    "documentation": "documentation", "export": "export", "import": "import",
}
MAX_PAIRS = 100


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def _digest(value):
    return hashlib.sha256(_json(value).encode()).hexdigest()


def fixture_hash():
    return _digest([FIXTURE_VERSION, HOME, PAGES, VARIANTS])


def _terms(value):
    return {VOCABULARY[w] for w in re.findall(r"[a-z]+", value.lower()) if w in VOCABULARY}


def scripted_actor(prompt, session):
    """Read only the prompt and public fixture observations."""
    home = session.read(START_PATH)
    words = _terms(prompt)
    ranked = sorted(home.links, key=lambda link: len(_terms(link[0]) & words), reverse=True)
    label, target = ranked[0]
    if not (_terms(label) & words):
        return None, None
    page = session.follow(home, target)
    if "pricing" in words:
        for line in page.paragraphs:
            match = re.fullmatch(r"Pro costs ([A-Z]{3}) (\d+)\.(\d{2}) per (month|year)\.", line)
            if match and "monthly" in prompt and match[4] == "month":
                return {"cents": 100 * int(match[2]) + int(match[3]), "currency": match[1],
                        "cadence": match[4]}, {"path": page.path, "text": line}
    elif "refund" in words:
        for line in page.paragraphs:
            match = re.fullmatch(r"Current: request a refund within (\d+) days; (.+)\.", line)
            if match:
                return {"days": int(match[1]), "method": match[2]}, {"path": page.path, "text": line}
    elif page.headings:
        return {"path": page.path, "heading": page.headings[0]}, {"path": page.path, "text": page.headings[0]}
    return None, None


class _Stop(Exception):
    pass


class Session:
    def __init__(self, variant, budget, clock=monotonic_ns):
        self.variant, self.budget, self.clock = variant, budget, clock
        self.start = clock()
        self.events = []

    def spent(self):
        return (self.clock() - self.start) // 1000

    def read(self, path):
        if self.spent() > self.budget["wallMicroseconds"]:
            raise _Stop("timeout")
        if len(self.events) >= self.budget["actions"]:
            raise _Stop("budget_exhausted")
        page = observe(self.variant, path)
        self.events.append({"kind": "observation", "elapsedUs": self.spent(),
                            "path": path, "observationBytes": len(_json(asdict(page)).encode("utf-8"))})
        return page

    def follow(self, page, path):
        if not any(href == path for _, href in page.links):
            raise ValueError("Destination was not observed in the fixture")
        return self.read(path)


def verify(task, answer, citation, observed_paths):
    gold, path, evidence = GOLD[task]
    correct = _json(answer) == _json(gold)
    grounded = correct and path in observed_paths and citation == {"path": path, "text": evidence}
    return {"correct": correct, "grounded": grounded}


def _outcome(record):
    terminal = record["terminal"]
    if terminal is not None:
        return terminal
    if record["elapsedUs"] > record["budget"]["wallMicroseconds"]:
        return "timeout"
    if len(record["events"]) > record["budget"]["actions"]:
        return "budget_exhausted"
    checked = verify(record["task"], record["answer"], record["citation"],
                     {item["path"] for item in record["events"]})
    return "incorrect" if not checked["correct"] else ("ungrounded" if not checked["grounded"] else "success")


def _attempt(task, pair, variant, budget, session=None, reader=scripted_actor,
             actor=ACTOR, profile=PROFILE):
    session = session if session is not None else Session(variant, budget)
    answer = citation = terminal = None
    try:
        answer, citation = reader(TASKS[task], session)
    except _Stop as exc:
        terminal = str(exc)
    except Exception as exc:
        terminal = "runner_error"
        if hasattr(session, "record_error"):
            session.record_error(exc)
    record = dict(schema=SCHEMA, suite=SUITE, fixture=FIXTURE_VERSION, fixtureHash=fixture_hash(),
                  actor=actor, verifier=VERIFIER, profile=profile, attemptId=f"{task}:{pair}:{variant}",
                  task=task, pair=pair, variant=variant, budget=budget, events=session.events,
                  elapsedUs=session.spent(), answer=answer, citation=citation, terminal=terminal)
    record["verification"] = verify(task, answer, citation, {e["path"] for e in session.events})
    record["outcome"] = _outcome(record)
    return record


def run(pairs=5, wall_ms=45000, actions=12):
    if not 1 <= pairs <= MAX_PAIRS or wall_ms < 1 or actions < 1:
        raise ValueError("Use 1–100 pairs and positive budgets")
    budget = {"wallMicroseconds": wall_ms * 1000, "actions": actions}
    manifest = dict(schema=SCHEMA, suite=SUITE, fixtureHash=fixture_hash(), actor=ACTOR,
                    verifier=VERIFIER, profile=PROFILE, pairs=pairs, budget=budget)
    records = [_attempt(task, pair, variant, budget) for task in TASKS for pair in range(1, pairs + 1)
               for variant in ("AB" if pair % 2 else "BA")]
    return manifest, records


def _nonnegative(value):
    return type(value) is int and value >= 0


def summarize(manifest, records, *, actor=ACTOR, profile=PROFILE):
    """Validate compatibility, replay verification, and retain every scheduled attempt."""
    pairs = manifest["pairs"]
    budget = manifest["budget"]
    common = dict(schema=SCHEMA, suite=SUITE, fixtureHash=fixture_hash(), actor=actor,
                  verifier=VERIFIER, profile=profile)
    if any(manifest.get(k) != v for k, v in common.items()):
        raise ValueError("Incompatible benchmark manifest")
    if not _nonnegative(pairs) or not 1 <= pairs <= MAX_PAIRS or set(budget) != {"actions", "wallMicroseconds"} or not all(
            _nonnegative(v) and v > 0 for v in budget.values()):
        raise ValueError("Invalid manifest schedule or budget")
    expected = {(task, pair, variant) for task in TASKS for pair in range(1, pairs + 1) for variant in VARIANTS}
    groups = {(task, variant): [] for task in TASKS for variant in VARIANTS}
    seen = set()
    for r in records:
        key = r["task"], r["pair"], r["variant"]
        if (any(r.get(k) != v for k, v in common.items()) or r.get("fixture") != FIXTURE_VERSION
                or r["budget"] != budget or key not in expected or key in seen or type(r["pair"]) is not int
                or r.get("attemptId") != f"{key[0]}:{key[1]}:{key[2]}"):
            raise ValueError("Incompatible or duplicate attempt")
        if not _nonnegative(r["elapsedUs"]) or r["terminal"] not in (None, *_TERMINALS):
            raise ValueError("Invalid attempt timing or terminal status")
        previous = 0
        paths = set()
        for event in r["events"]:
            if (event["kind"] != "observation" or event["path"] not in (START_PATH, *PAGES)
                    or not _nonnegative(event["observationBytes"]) or not _nonnegative(event["elapsedUs"])
                    or not previous <= event["elapsedUs"] <= r["elapsedUs"]):
                raise ValueError("Invalid observation event")
            previous = event["elapsedUs"]
            paths.add(event["path"])
        if r["verification"] != verify(r["task"], r["answer"], r["citation"], paths) or r["outcome"] != _outcome(r):
            raise ValueError("Attempt does not match replayed verification")
        seen.add(key)
        groups[key[0], key[2]].append(r)
    if expected != seen:
        raise ValueError("Incomplete benchmark schedule; missing attempts cannot be scored as success")
    return dict(
        suite=SUITE, actor=actor, profile=profile, pairs=pairs, budget=budget,
        byVariant={v: _stats([r for (t, var), rs in groups.items() if var == v for r in rs]) for v in VARIANTS},
        byTask={t: {v: _stats(groups[t, v]) for v in VARIANTS} for t in TASKS},
    )


_TERMINALS = ("timeout", "budget_exhausted", "access_blocked", "oracle_unavailable", "runner_error")


def _stats(records):
    counts = Counter(r["outcome"] for r in records)
    successes = [r for r in records if r["outcome"] == "success"]
    eligible = len(records) - sum(counts[k] for k in ("access_blocked", "oracle_unavailable", "runner_error"))
    return dict(scheduled=len(records), eligible=eligible, verifiedWithinBudget=len(successes),
                outcomes={name: counts[name] for name in ("success", *ERRORS)},
                medianSuccessMs=median(r["elapsedUs"] for r in successes) / 1000 if successes else None)


def write_replay(path, manifest, records):
    with Path(path).open("w", encoding="utf-8") as file:
        file.write(_json({"manifest": manifest}) + "\n")
        for record in records:
            file.write(_json(record) + "\n")


def read_replay(path):
    with Path(path).open(encoding="utf-8") as file:
        lines = iter(file)
        first = next(lines, None)
        if first is None:
            raise ValueError("Empty benchmark trace")
        return summarize(json.loads(first)["manifest"], [json.loads(line) for line in lines])


def demo():
    manifest, records = run()
    return {"manifest": manifest, "summary": summarize(manifest, records), "attempts": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("run")
    create.add_argument("--pairs", type=int, default=5)
    create.add_argument("--wall-ms", type=int, default=45000)
    create.add_argument("--actions", type=int, default=12)
    create.add_argument("--trace", required=True, type=Path)
    replay = sub.add_parser("replay")
    replay.add_argument("trace", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "run":
            manifest, records = run(args.pairs, args.wall_ms, args.actions)
            result = summarize(manifest, records)
            write_replay(args.trace, manifest, records)
        else:
            result = read_replay(args.trace)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
