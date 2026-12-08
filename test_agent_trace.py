import unittest
from time import monotonic
from unittest.mock import Mock
from agent_trace import RunTrace


class TraceTests(unittest.TestCase):
    def trial(self, html_headings, name):
        trace = RunTrace(0, monotonic())
        for _ in range(175):
            trace.event("resource", decision="blocked")
        page = Mock()
        page.locator.return_value.all_inner_texts.return_value = html_headings
        ax = [dict(ignored=False, role={"value":"heading"}, name={"value":name},
                   properties=[{"name":"level","value":{"value":1}}])]
        return trace.finish(page,ax)

    def test_oracle_and_bounded_events(self):
        for expected,name,outcome in [(["Unique heading"],"Unique  heading","passed"),
                                      (["Unique heading"],"Different heading","failed"),
                                      ([],"Missing heading","unscorable")]:
            with self.subTest(outcome=outcome):
                trace = self.trial(expected,name)
                self.assertEqual(trace["outcome"],outcome)
                self.assertEqual(trace["droppedEvents"],{"resource":15})
                self.assertEqual([e["kind"] for e in trace["events"][-3:]],["observe","select","verify"])
                self.assertNotIn(name,str(trace))
