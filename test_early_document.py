import unittest

from playwright.sync_api import sync_playwright

from collector import SAMPLE
from structural import CHECKS


class EarlyDocumentTests(unittest.TestCase):
    def test_sampling_before_body_exists_and_after_it_appears(self):
        with sync_playwright() as driver:
            with driver.chromium.launch(chromium_sandbox=True) as browser:
                page = browser.new_page()
                page.evaluate("document.body.remove()")
                self.assertEqual(page.evaluate(SAMPLE)["text"], "")
                self.assertEqual(page.evaluate(CHECKS)["controlCount"], 0)
                page.set_content("<main>Page is ready</main><button>Continue</button>")
                self.assertEqual(page.evaluate(SAMPLE)["text"], "Page is ready")
                self.assertEqual(page.evaluate(CHECKS)["controlCount"], 1)

    def test_link_ambiguity_is_scoped_to_landmark(self):
        with sync_playwright() as driver:
            with driver.chromium.launch(chromium_sandbox=True) as browser:
                page = browser.new_page()
                page.set_content('<nav><a href="/a">Read</a><a href="/b">Read</a></nav>'
                                 '<main><a href="/a">Read</a><a href="/a">Read</a></main>')
                self.assertEqual(page.evaluate(CHECKS)["uniqueLinks"], 0.5)
