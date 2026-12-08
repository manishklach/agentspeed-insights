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
        origin = "http://127.0.0.1:8765"
        with tempfile.TemporaryDirectory() as folder:
            for name in ("server.py","fixtures.py","isolated.py","chromium-seccomp.json","collector.py","awps.py","structural.py","scoring.py","index.html","style.css","app.js"):
                copy(Path(__file__).parent/name,folder)
            server = subprocess.Popen([sys.executable,"server.py"],cwd=folder)
            try:
                for _ in range(50):
                    self.assertIsNone(server.poll(),"Test requires port 8765")
                    try:
                        with urlopen(origin,timeout=.5):
                            break
                    except OSError:
                        time.sleep(.1)
                with sync_playwright() as driver:
                    with driver.chromium.launch(chromium_sandbox=True) as browser:
                        page=browser.new_page()
                        page.goto(origin)
                        page.get_by_role("button",name="Analyze page").click()
                        page.get_by_text("Analysis complete.",exact=True).wait_for(timeout=60000)
                        link=page.locator("#download").get_attribute("href")
                        report=page.request.get(origin+link)
                        self.assertEqual(report.status,200)
                        self.assertEqual(len(report.json()["observation"]["runs"]),3)
                        self.assertIn("attachment",report.headers["content-disposition"])
                        blocked=page.request.post(origin+"/v1/audits",data={"url":"http://localhost"},headers={"Origin":origin})
                        self.assertEqual(blocked.status,403)
            finally:
                server.terminate()
                server.wait(timeout=10)




