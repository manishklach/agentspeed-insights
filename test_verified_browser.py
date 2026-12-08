from dataclasses import dataclass
import json
import os
from pathlib import Path
import unittest
from unittest.mock import Mock

from verified_benchmark import Session, _Stop
from verified_browser import ORIGIN, OpenAIReader, browser_summary, fixture_document, fixture_route, run


class ModelSession(Session):
    def __init__(self, variant="B"):
        super().__init__(variant, {"actions":3,"wallMicroseconds":1000000})
        self.modelCalls = []
        self.debug = {"actions":[]}

    def remaining_ms(self):
        return 1000


def response(message, model="test-2026-01-01", usage=True):
    return {"status":"completed","model":model,
            "output":[{"type":"message","content":[{"type":"output_text","text":json.dumps(message)}]}],
            "usage":({"input_tokens":30,"output_tokens":12,"input_tokens_details":{"cached_tokens":4}}
                     if usage else None)}


class BrowserProfileTests(unittest.TestCase):
    def test_fixture_routes_are_closed(self):
        @dataclass
        class Request:
            method: str
            url: str

        route = Mock(request=Request("GET",ORIGIN + "/"))
        fixture_route("A",route)
        self.assertIn("Read more",route.fulfill.call_args.kwargs["body"])
        self.assertNotIn("Read more",fixture_document("B","/"))
        for req in (Request("POST",ORIGIN+"/"), Request("GET","https://elsewhere.invalid/"),
                    Request("GET",ORIGIN+"/missing"), Request("GET",ORIGIN+"/?x=1")):
            route = Mock(request=req)
            fixture_route("A",route)
            route.abort.assert_called_once()
            route.fulfill.assert_not_called()

    def test_model_observes_links_then_submits_evidence(self):
        select = response({"action":"follow","link":3})
        answer = {"path":"/docs/export/csv","heading":"Export CSV"}
        citation = {"path":answer["path"],"text":answer["heading"]}
        submit = response({"action":"answer","answer":answer,"citation":citation},usage=False)
        api = Mock(side_effect=[select,submit])
        session = ModelSession()
        actor = OpenAIReader("test-2026-01-01","not-a-real-token",request=api)
        self.assertEqual(actor("Go to the CSV export documentation",session),(answer,citation))
        first = api.call_args_list[0].args[0]
        self.assertFalse(first["store"])
        self.assertNotIn("/docs/export/csv",first["input"])
        self.assertNotIn("not-a-real-token",json.dumps(first))
        self.assertEqual(session.modelCalls[0]["cachedInputTokens"],4)
        self.assertIsNone(session.modelCalls[1]["outputTokens"])
        self.assertEqual([e["path"] for e in session.events],["/","/docs/export/csv"])

    def test_model_cannot_navigate_to_arbitrary_destination(self):
        api = Mock(return_value=response({"action":"follow","link":"https://elsewhere.invalid/"}))
        session = ModelSession()
        self.assertEqual(OpenAIReader("test-2026-01-01","dummy",api)("Find docs",session),(None,None))
        self.assertEqual(len(session.events),1)

    def test_provider_timeout_and_wrong_snapshot(self):
        with self.assertRaisesRegex(_Stop,"timeout"):
            OpenAIReader("test-2026-01-01","dummy",Mock(side_effect=TimeoutError))("Find docs",ModelSession())
        wrong = response({"action":"answer","answer":None},model="another-model")
        with self.assertRaisesRegex(ValueError,"snapshot"):
            OpenAIReader("test-2026-01-01","dummy",Mock(return_value=wrong))("Find docs",ModelSession())

    def test_actual_chromium_and_replay_summary(self):
        from playwright.sync_api import sync_playwright
        executable = os.getenv("AGENTSPEED_CHROMIUM_EXECUTABLE")
        if not executable and os.getenv("AGENTSPEED_TEST_VERIFIED_BROWSER") != "1":
            with sync_playwright() as driver:
                if not Path(driver.chromium.executable_path).is_file():
                    self.skipTest("Playwright Chromium is not installed")
        manifest, rows = run(1, executable=executable)
        data = browser_summary(manifest,rows)
        self.assertEqual([data["byVariant"][v]["verifiedWithinBudget"] for v in "AB"], [2,3])
        self.assertEqual(data["completionDeltaPP"]["byTask"]["csv-export-docs"],100)
        self.assertEqual(data["lab"]["A"]["protocol"],"fixture-dom-0.2")
        lab = data["lab"]
        self.assertLess(lab["A"]["experimentalDiagnostics"]["AWS-03"]["median"],
                        lab["B"]["experimentalDiagnostics"]["AWS-03"]["median"])
        self.assertEqual(data["modelCalls"],0)
        self.assertEqual(rows[0]["debug"]["observations"][0]["snapshot"]["path"], "/")
        prior = rows[0]["debug"]["observations"][0]["snapshot"]["path"]
        rows[0]["debug"]["observations"][0]["snapshot"]["path"] = "/pricing"
        with self.assertRaisesRegex(ValueError,"Debug observation"):
            browser_summary(manifest,rows)
        rows[0]["debug"]["observations"][0]["snapshot"]["path"] = prior
        rows[0]["browserSignature"] = "wrong"
        with self.assertRaisesRegex(ValueError,"Chromium attempt"):
            browser_summary(manifest,rows)

    @unittest.skipUnless(os.getenv("AGENTSPEED_CHROMIUM_EXECUTABLE"), "optional custom-browser adapter smoke")
    def test_mocked_model_with_actual_browser(self):
        def provider(payload, timeout):
            inputs = json.loads(payload["input"])
            page = inputs["observations"][-1]
            prompt = inputs["task"]
            if page["path"] == "/":
                text = "Pricing" if "price" in prompt else ("Refund policy" if "refund" in prompt else "CSV export documentation")
                picked = [link["index"] for link in page["links"] if link["label"] == text]
                if not picked:
                    return response({"action":"answer","answer":None,"citation":None})
                return response({"action":"follow","link":picked[0]})
            self.assertGreater(timeout,0)
            if page["path"] == "/pricing":
                answer = {"cents":2900,"currency":"USD","cadence":"month"}
                proof = page["paragraphs"][0]
            elif page["path"] == "/refunds":
                answer = {"days":30,"method":"original payment method"}
                proof = page["paragraphs"][0]
            else:
                proof = page["headings"][0]
                answer = {"path":page["path"],"heading":proof}
            return response({"action":"answer","answer":answer,"citation":{"path":page["path"],"text":proof}})

        reader = OpenAIReader("test-2026-01-01","dummy",provider)
        manifest, rows = run(1,reader,reader.model,executable=os.environ["AGENTSPEED_CHROMIUM_EXECUTABLE"])
        summary = browser_summary(manifest, rows)
        self.assertEqual(summary["modelCalls"],11)
        self.assertEqual(summary["tokenUsage"],{"inputTokens":330,"cachedInputTokens":44,"outputTokens":132})
        self.assertEqual([summary["byVariant"][v]["verifiedWithinBudget"] for v in "AB"], [2,3])
