import io
import sqlite3
import unittest
from unittest.mock import Mock, patch

import server
from awps import tokens
from collector import stable_sample


class ReviewRegressions(unittest.TestCase):
    def test_readiness_tolerates_small_text_change(self):
        sample=dict(text=" ".join(str(i) for i in range(100)),heading=["Title"],buttons=["Read"])
        self.assertTrue(stable_sample(sample,{**sample,"text":sample["text"]+" updated"}))
        self.assertFalse(stable_sample(sample,{**sample,"buttons":["Next"]}))
        self.assertFalse(stable_sample(sample,{**sample,"text":"Completely different"}))

    def test_tokenizer(self):
        self.assertEqual(tokens("Don't café!"),["don","'","t","café","!"])

    def test_enqueue_failure_releases_slot(self):
        request=Mock()
        url=next(iter(server.PAGES))
        data=server.json.dumps({"url":url}).encode()
        request.path="/v1/audits"
        request.headers={"Host":server.HOST,"Origin":"http://"+server.HOST,"Content-Length":str(len(data))}
        request.rfile=io.BytesIO(data)
        with patch.object(server,"database",side_effect=sqlite3.OperationalError("unavailable")):
            server.Handler.do_POST(request)
        self.assertEqual(request.send.call_args.args[0],503)
        self.assertTrue(server.slot.acquire(False))
        server.slot.release()
