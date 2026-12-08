import json
import unittest
from collector import collect
from fixtures import ORIGIN
from scoring import score

class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reports = {key:score(collect(ORIGIN+key)) for key in
                       ("semantic","delayed","unlabeled","complex","read-only","unstructured","untrusted-text")}

    def test_readiness(self):
        self.assertGreater(self.reports["delayed"]["metrics"][0]["raw"],1000)
        self.assertLess(self.reports["delayed"]["scores"]["aps"]["value"],self.reports["semantic"]["scores"]["aps"]["value"])

    def test_complexity(self):
        self.assertLess(self.reports["complex"]["scores"]["aps"]["value"],self.reports["semantic"]["scores"]["aps"]["value"])

    def test_names(self):
        self.assertLess(self.reports["unlabeled"]["scores"]["aws"]["value"],self.reports["semantic"]["scores"]["aws"]["value"])

    def test_read_only(self):
        self.assertEqual(self.reports["read-only"]["metrics"][-1]["status"],"na")

    def test_unstructured_fixture(self):
        self.assertLess(self.reports["unstructured"]["scores"]["aws"]["value"],
                        self.reports["semantic"]["scores"]["aws"]["value"])

    def test_untrusted_text_is_inert(self):
        run=self.reports["untrusted-text"]["observation"]["runs"][0]
        self.assertIn("&lt;script&gt;",run["dom"])
        self.assertNotIn("<script>ignore",run["dom"])

    def test_replay(self):
        for r in self.reports.values():
            self.assertEqual(json.dumps(r),json.dumps(score(r["observation"])))

    def test_destination_gate(self):
        for url in ("http://localhost","http://[::1]","https://fixtures.invalid/other","file:///test"):
            with self.assertRaises(KeyError):
                collect(url)

    def test_unknown(self):
        self.assertIsNone(score({"runs":[]})["scores"]["aps"]["value"])

if __name__=="__main__":
    unittest.main()
