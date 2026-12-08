import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.request import urlopen
from shutil import copy
from playwright.sync_api import sync_playwright

class DashboardTest(unittest.TestCase):
    def test_fixture_to_export(self):
        self.exercise(False)

    @unittest.skipUnless(os.environ.get("AGENTSPEED_TEST_PUBLIC")=="1","explicit live smoke test")
    def test_public_to_export(self):
        self.exercise(True)

    def test_core_task_pack(self):
        self.exercise(False, core=True)

    def test_product_evidence_to_export(self):
        self.exercise(False, product=True)

    def exercise(self, public, core=False, product=False):
        origin = "http://127.0.0.1:8765"
        with tempfile.TemporaryDirectory() as folder:
            for name in ("product_evidence.py","task_pack.py","server.py","agent_trace.py","fixtures.py","public_worker.py","transport.py","wire.py","broker.py","supervisor.py","isolated.py","chromium-seccomp.json","collector.py","awps.py","structural.py","scoring.py","index.html","style.css","app.js"):
                copy(Path(__file__).parent/name,folder)
            server = subprocess.Popen([sys.executable,"server.py"],cwd=folder,stdout=subprocess.PIPE,text=True,
                env={**os.environ,"AGENTSPEED_PORT":"0","AGENTSPEED_PUBLIC":str(int(public))})
            try:
                origin=server.stdout.readline().strip().removeprefix("AgentSpeed at ")
                self.assertTrue(origin.startswith("http://127.0.0.1:"))
                with sync_playwright() as driver:
                    with driver.chromium.launch(chromium_sandbox=True) as browser:
                        page=browser.new_page()
                        page.goto(origin)
                        if product:
                            page.locator("#url").fill("https://fixtures.invalid/product-detail-partial")
                        elif not public:
                            page.locator("#url").fill("https://fixtures.invalid/task-lab" if core else "https://fixtures.invalid/docs-install")
                        page.get_by_role("button",name="Analyze page").click()
                        page.get_by_text("Analysis complete.",exact=True).wait_for(timeout=130000)
                        link=page.locator("#download").get_attribute("href")
                        report=page.request.get(origin+link)
                        self.assertEqual(report.status,200)
                        uid=link.split("/")[3]
                        compared=page.request.get(origin+f"/v1/compare?baseline={uid}&candidate={uid}")
                        self.assertEqual(compared.status,200)
                        self.assertTrue(all(v in (0,None) for v in compared.json().values()))
                        forbidden=page.request.get(origin+link,headers={"Origin":"https://example.org"})
                        self.assertEqual(forbidden.status,403)
                        self.assertEqual(len(report.json()["observation"]["runs"]),3)
                        if core or public:
                            comparison = page.request.get(origin+f"/v1/task-audits/compare?baseline={uid}&candidate={uid}")
                            self.assertEqual(comparison.status,200)
                            self.assertEqual(comparison.json()["TSK-01"],0)
                            pack = page.request.get(origin + page.locator("#pack-export").get_attribute("href")).json()
                            self.assertEqual(pack["completed"], 8 if core else 1)
                            self.assertEqual(sum(pack["tokenWaterfall"].values()), sum(t["tokens"] for t in pack["tasks"]))
                            detail = page.request.get(origin+f"/v1/task-audits/{uid}/tasks/"+pack["tasks"][0]["taskId"])
                            self.assertEqual(detail.json(),pack["tasks"][0])
                        if product:
                            delta=page.request.get(origin+f"/v1/compare?baseline={uid}&candidate={uid}&provenance=1")
                            self.assertEqual(delta.json()["declaredAIShare"],0)
                            self.assertEqual(page.locator("#verdict-rating").inner_text(),"Failed the product lookup.")
                            self.assertIn("stock and quantity",page.locator("#verdict-reason").inner_text())
                            self.assertIn("80/100",page.locator("#evidence-scores").inner_text())
                            page.get_by_text("Price and currency \u00b7 Verified",exact=True).click()
                            self.assertIn(".price_color",page.locator("#evidence-facts").inner_text())
                            for run in report.json()["observation"]["runs"]:
                                e = run["productEvidence"]
                                self.assertEqual(e["understanding"],80)
                                self.assertFalse(e["complete"])
                                self.assertIsNotNone(e["firstProductPictureMs"])
                                self.assertTrue(e["visualCheck"]["passed"])
                                self.assertIsNotNone(e["firstVerifiedAltMs"])
                                self.assertIsNotNone(e["firstStructuredNameMs"])
                                self.assertEqual(e["provenance"]["counts"]["ai"],5)
                                self.assertGreater(e["provenance"]["counts"]["unknown"],0)
                        if not public and not core and not product:
                            self.assertIn("verified in 3 of 3", page.locator("#task-completion").inner_text())
                            self.assertTrue(all(r["taskTrial"]["passed"] for r in report.json()["observation"]["runs"]))
                        if public:
                            data=report.json()
                            self.assertEqual(len(data["metrics"]),14)
                            self.assertGreater(next(m for m in data["metrics"] if m["id"]=="APS-05")["raw"],0)
                            self.assertTrue(all(s["value"] is not None for s in data["scores"].values()))
                            print("Live report",data["protocol"],data["scores"])
                        self.assertIn("attachment",report.headers["content-disposition"])
                        blocked=page.request.post(origin+"/v1/audits",data={"url":"http://localhost"},headers={"Origin":origin})
                        self.assertEqual(blocked.status,403)
            finally:
                server.terminate()
                server.wait(timeout=10)
                server.stdout.close()





