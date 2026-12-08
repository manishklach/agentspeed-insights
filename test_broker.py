import unittest
from broker import Broker, Blocked

URL="https://example.com/"
class BrokerTests(unittest.TestCase):
    def test_cross_origin_redirect(self):
        calls=[]
        def read(url,limit):
            calls.append(url)
            return (404,"",None,b"") if url.endswith("robots.txt") else (302,"","http://127.0.0.1",b"")
        with self.assertRaises(Blocked): Broker(URL,read).resource(URL)
        self.assertEqual(calls,[URL+"robots.txt",URL])

    def test_robots(self):
        def read(url,limit):
            self.assertTrue(url.endswith("robots.txt"))
            return 200,"text/plain",None,b"User-agent: *\nDisallow: /"
        with self.assertRaises(Blocked): Broker(URL,read).resource(URL)

    def test_write_method(self):
        with self.assertRaises(Blocked): Broker(URL).resource(URL,"POST")

    def test_redirect_cap(self):
        def read(url,limit):
            return (404,"",None,b"") if url.endswith("robots.txt") else (302,"","/loop",b"")
        broker=Broker(URL,read)
        with self.assertRaises(Blocked): broker.resource(URL)
        self.assertEqual(broker.count,7)
