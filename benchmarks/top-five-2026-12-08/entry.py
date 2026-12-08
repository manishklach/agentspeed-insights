"""Benchmark image entrypoint. Preserve the production broker and collection policy."""
import re
from time import monotonic
from urllib.parse import urlsplit

import live
import worker
from task_pack import tokens

BRANDS = {"www.google.com":"Google", "www.youtube.com":"YouTube", "www.facebook.com":"Facebook",
          "www.instagram.com":"Instagram", "chatgpt.com":"ChatGPT"}


def identify_service(page, url):
    brand = BRANDS[urlsplit(url).hostname]
    start = monotonic()
    title = page.title()
    words = tokens(title)
    hits = sum(word.casefold() == brand.casefold() for word in words)
    selector = "head > title"
    oracle = page.locator(selector).all_text_contents()
    passed = bool(hits and oracle == [title])
    return {"pack":"identify-service.v1","task":"Identify the service from its document title",
            "expected":brand,"verification":"whole-token brand match and DOM title equality",
            "passed":passed,"groundedBrand":brand if passed else None,"selector":selector,
            "wallSeconds":monotonic()-start,"steps":[{"action":"read document title","inputTokens":len(words)}],
            "tokenWaterfall":{"answer":hits,"context":len(words)-hits},
            "tokenizer":"unicode-word-punctuation-v1","scores":{"ATS":None,"AE":None}}


live.run_pack = identify_service
worker.main()
