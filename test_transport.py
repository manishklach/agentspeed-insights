import socket
import unittest
from unittest.mock import Mock
from transport import resolve

class DestinationTests(unittest.TestCase):
    def records(self,*addresses):
        return [(socket.AF_INET6 if ":" in ip else socket.AF_INET,socket.SOCK_STREAM,0,"",(ip,443)) for ip in addresses]

    def test_denied_addresses(self):
        for address in ("127.0.0.1","169.254.169.254","10.1.1.1","::1","::ffff:8.8.8.8","168.63.129.16","224.0.0.1"):
            with self.subTest(address=address), self.assertRaises(ValueError):
                resolve("https://example.com/",lambda *a,**kw:self.records(address))

    def test_mixed_dns(self):
        with self.assertRaises(ValueError):
            resolve("https://example.com/",lambda *a,**kw:self.records("8.8.8.8","127.0.0.1"))

    def test_pin(self):
        dns=Mock(side_effect=[self.records("8.8.8.8"),self.records("127.0.0.1")])
        target=resolve("https://example.com/page",dns)
        self.assertEqual(target.address,("8.8.8.8",443))
        dns.assert_called_once()

    def test_invalid_url(self):
        for url in ("file:///a","http://localhost/","https://example.com:8443/","https://a:b@example.com/"):
            with self.assertRaises(ValueError): resolve(url)
