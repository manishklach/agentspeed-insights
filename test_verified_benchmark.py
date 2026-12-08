import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from verified_benchmark import GOLD, run, summarize, verify
from verified_fixture import observe


class VerifiedBenchmarkTests(unittest.TestCase):
    def test_pair_only_changes_export_label(self):
        a, b = observe("A", "/"), observe("B", "/")
        self.assertEqual(a.links[:-1], b.links[:-1])
        self.assertEqual(a.links[-1][1], b.links[-1][1])
        self.assertNotEqual(a.links[-1][0], b.links[-1][0])
        self.assertEqual(observe("A", "/pricing"), observe("B", "/pricing"))

    def test_smoke_and_negative_controls(self):
        manifest, rows = run()
        result = summarize(manifest, rows)
        self.assertEqual([r["variant"] for r in rows[:4]], list("ABBA"))
        self.assertEqual([result["byVariant"][v]["verifiedWithinBudget"] for v in "AB"], [10, 15])
        self.assertEqual(result["byTask"]["csv-export-docs"]["A"]["outcomes"]["incorrect"], 5)
        for task in ("pro-monthly-price", "current-refund-policy"):
            for v in "AB":
                self.assertEqual(result["byTask"][task][v]["verifiedWithinBudget"], 5)

    def test_strict_oracle_and_grounding(self):
        task = "pro-monthly-price"
        answer, path, text = GOLD[task]
        self.assertEqual(verify(task, {**answer, "cadence":"year"}, {"path":path,"text":text}, {path}),
                         {"correct":False,"grounded":False})
        self.assertFalse(verify(task, {**answer, "cents":2900.0}, {"path":path,"text":text}, {path})["correct"])
        self.assertEqual(verify(task, answer, {"path":path,"text":text}, {"/"}),
                         {"correct":True,"grounded":False})
        self.assertTrue(verify(task, answer, {"path":path,"text":text}, {path})["grounded"])

    def test_all_failed_is_zero_not_missing(self):
        manifest, rows = run(pairs=1, actions=1)
        result = summarize(manifest, rows)
        for group in result["byVariant"].values():
            self.assertEqual(group["verifiedWithinBudget"], 0)
            self.assertEqual(group["outcomes"]["budget_exhausted"], 3)
            self.assertEqual(group["eligible"], 3)
            self.assertIsNone(group["medianSuccessMs"])

    def test_missing_duplicate_incompatible_and_tampered(self):
        manifest, rows = run(pairs=1)
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            summarize(manifest, rows[:-1])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            summarize(manifest, rows + rows[:1])
        with self.assertRaisesRegex(ValueError, "Incompatible"):
            summarize({**manifest, "suite":"different"}, rows)
        changed = copy.deepcopy(rows)
        changed[0]["outcome"] = "incorrect"
        with self.assertRaisesRegex(ValueError, "replayed"):
            summarize(manifest, changed)

    def test_blocked_and_timeout_preserve_denominators(self):
        manifest, rows = run(pairs=1)
        rows[0].update(terminal="access_blocked", outcome="access_blocked", events=[],
                       answer=None, citation=None, verification={"correct":False,"grounded":False})
        rows[1].update(elapsedUs=manifest["budget"]["wallMicroseconds"] + 1, outcome="timeout")
        groups = summarize(manifest, rows)["byVariant"]
        self.assertEqual(groups["A"]["scheduled"], 3)
        self.assertEqual(groups["A"]["eligible"], 2)
        self.assertEqual(groups["A"]["outcomes"]["access_blocked"], 1)
        self.assertEqual(groups["B"]["outcomes"]["timeout"], 1)

    def test_cli_round_trip(self):
        entry = Path(__file__).with_name("verified_benchmark.py")
        with tempfile.TemporaryDirectory() as tmp:
            trace = str(Path(tmp) / "attempts.jsonl")
            out = subprocess.check_output([sys.executable, str(entry), "run", "--pairs", "2", "--trace", trace])
            replay = subprocess.check_output([sys.executable, str(entry), "replay", trace])
            self.assertEqual(json.loads(out), json.loads(replay))
