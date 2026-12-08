"""Synthetic, in-memory website. No network or external browser permissions."""
from dataclasses import dataclass
from html.parser import HTMLParser

FIXTURE_VERSION = "docs-and-pricing.v1"
START_PATH = "/"
HOME = """<h1>Example Service</h1>
<a href="/pricing">Pricing</a><a href="/refunds">Refund policy</a>
<a href="/docs/import/csv">CSV import documentation</a><a href="/docs/export/csv">{link}</a>"""
PAGES = {
    "/pricing": "<h1>Pricing</h1><p>Pro costs USD 29.00 per month.</p><p>Pro costs USD 290.00 per year.</p>",
    "/refunds": "<h1>Refund policy</h1><p>Current: request a refund within 30 days; original payment method.</p>"
                "<p>Archived: request a refund within 14 days; store credit.</p>",
    "/docs/import/csv": "<h1>Import CSV</h1>",
    "/docs/export/csv": "<h1>Export CSV</h1>",
}
VARIANTS = {"A": "Read more", "B": "CSV export documentation"}


@dataclass(frozen=True)
class Observation:
    path: str
    headings: tuple
    paragraphs: tuple
    links: tuple


class _Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tag = None
        self.href = None
        self.parts = []
        self.headings, self.paragraphs, self.links = [], [], []

    def handle_starttag(self, tag, attrs):
        if tag in ("h1", "p", "a"):
            self.tag, self.parts = tag, []
            self.href = dict(attrs).get("href")

    def handle_data(self, data):
        if self.tag:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == self.tag:
            text = "".join(self.parts).strip()
            if tag == "a":
                self.links.append((text, self.href))
            else:
                (self.headings if tag == "h1" else self.paragraphs).append(text)
            self.tag = None


def observe(variant, path):
    parser = _Document()
    parser.feed(HOME.format(link=VARIANTS[variant]) if path == START_PATH else PAGES[path])
    return Observation(path, tuple(parser.headings), tuple(parser.paragraphs), tuple(parser.links))
