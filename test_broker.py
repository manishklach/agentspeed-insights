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
        with self.assertRaises(Blocked): Broker(URL,lambda *_:self.fail("Unexpected read")).resource(URL,"POST")

    def test_redirect_cap(self):
        def read(url,limit):
            return (404,"",None,b"") if url.endswith("robots.txt") else (302,"","/loop",b"")
        broker=Broker(URL,read)
        with self.assertRaises(Blocked): broker.resource(URL)
        self.assertEqual(broker.count,7)

    def test_www_redirect_checks_policy_on_each_origin(self):
        canonical="https://www.example.com/"
        calls=[]
        def read(url,limit):
            calls.append(url)
            return 301,"",canonical+("robots.txt" if url.endswith("robots.txt") else ""),b""
        def www(url,limit):
            calls.append(url)
            return 200,"text/plain",None,b"User-agent: *\nAllow: /" if url.endswith("robots.txt") else b"page"
        broker=Broker(URL,read,lambda url:www)
        self.assertEqual(broker.resource(URL,document=True)[0],canonical)
        self.assertEqual(calls,[URL+"robots.txt",canonical+"robots.txt",URL,canonical+"robots.txt",canonical])
        self.assertEqual(broker.count,len(calls))

    def test_policy_redirect_to_unrelated_host_stays_blocked(self):
        def read(url,limit):
            return 301,"","https://elsewhere.example/robots.txt",b""
        def unexpected(url):
            self.fail("Unexpected gateway")
        with self.assertRaises(Blocked):
            Broker(URL,read,unexpected).resource(URL,document=True)

    def test_subresource_cannot_switch_to_www_gateway(self):
        def read(url,limit):
            if url.endswith("robots.txt"):
                return 404,"",None,b""
            return 301,"","https://www.example.com/app.js",b""
        broker=Broker(URL,read,lambda url:self.fail("Unexpected gateway"))
        with self.assertRaises(Blocked):
            broker.resource(URL+"app.js")
