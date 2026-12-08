import unittest
from public_scoring import report
from awps import SPEC

class PublicScoringTests(unittest.TestCase):
    def runs(self):
        checks=dict(linkCount=2,controlCount=2,structuredCount=0,stateCount=0,recoveryCount=2)
        values={key:good for key,(_,good,_) in SPEC.items()}
        values.update({"APS-07":None,"AWS-05":None,"AWS-06":None})
        return [dict(values=values.copy(),checks=checks.copy(),buttonCount=2,denied=0) for _ in range(3)]

    def test_empty_optional_dimensions(self):
        scores=report(self.runs(),"test")["scores"]
        self.assertEqual(scores["aws"]["value"],100)
        self.assertEqual(scores["aws"]["coverage"],1)

    def test_missing_critical_observation(self):
        runs=self.runs()
        runs[1]["values"]["APS-01"]=None
        score=report(runs,"test")["scores"]["aps"]
        self.assertIsNone(score["value"])
        self.assertIn("Critical observation unavailable",score["reasons"])

    def test_partial_collection(self):
        runs=self.runs()
        runs[0]["denied"]=1
        self.assertTrue(all(s["value"] is None for s in report(runs,"test")["scores"].values()))

    def test_censored_deadline(self):
        runs=self.runs()
        for r in runs: r["values"]["APS-02"]=None
        result=report(runs,"test")["metrics"][1]
        self.assertEqual((result["status"],result["normalized"]),("censored",0))
