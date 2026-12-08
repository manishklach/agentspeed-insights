"""Read-only product evidence protocol. Ground truth is independent of each capture."""
from time import monotonic
from datetime import datetime, timezone
import zlib

BOOK = "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
FIXTURE = "https://fixtures.invalid/product-detail"
PARTIAL = FIXTURE + "-partial"
FACTS = [
    ("Product name", ".product_main h1", "A Light in the Attic"),
    ("Price and currency", ".product_main .price_color", "£51.77"),
    ("Stock and quantity", ".product_main .availability", "In stock (22 available)"),
    ("Product identifier", "tr", "a897fe39b1053632"),
    ("Product type", "tr", "Books"),
]
IMAGE = "#product_gallery img"

SAMPLE = """({facts, image}) => {
  const visible = e => e && e.checkVisibility({checkOpacity:true, checkVisibilityCSS:true}) && e.getClientRects().length > 0;
  const norm = s => s.replace(/\\s+/g,' ').trim();
  const inFrame = e => {
    const r=e.getBoundingClientRect();
    return visible(e) && e.complete && e.naturalWidth>0 && r.width>0 && r.height>0 &&
      r.top<innerHeight && r.bottom>0 && r.left<innerWidth && r.right>0;
  };
  const matches = facts.map(([label,selector,expected]) => {
    let nodes = [...document.querySelectorAll(selector)];
    if (selector === 'tr') nodes = nodes.filter(r => norm(r.querySelector('th')?.innerText || '') ===
      (label === 'Product identifier' ? 'UPC' : 'Product Type')).map(r=>r.querySelector('td'));
    nodes=nodes.filter(visible);
    return nodes.length===1 && norm(nodes[0].innerText)===expected;
  });
  const cover = image && document.querySelector(image);
  const altMatches = !!cover && cover.getAttribute('alt')?.trim() === facts[0]?.[2];
  let structured = false;
  if (image) {
    for (const script of document.querySelectorAll('script[type="application/ld+json"]')) {
      if (script.textContent.length > 100000) continue;
      try {
        const obj=JSON.parse(script.textContent);
        const items=Array.isArray(obj) ? obj : obj?.['@graph'] || [obj];
        if (Array.isArray(items) && items.some(item =>
          ['Book','Product'].includes(item?.['@type']) && item.name === facts[0][2])) structured=true;
      } catch {}
    }
  }
  return {matches, altMatches, structured, picture:[...document.images].some(inFrame),
          productPicture:image && [...document.querySelectorAll(image)].some(inFrame)};
}"""

PROVENANCE = """() => {
  const counts={ai:0,human:0,unknown:0};
  if (!document.body) return {counts,complete:false};
  const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  let n, scanned=0;
  while ((n=walker.nextNode())) {
    if (++scanned>50000) return {counts,complete:false};
    const e=n.parentElement;
    if (!e || e.closest('script,style,noscript,template') || !n.textContent.trim() ||
        !e.checkVisibility({checkOpacity:true,checkVisibilityCSS:true})) continue;
    const r=document.createRange(); r.selectNodeContents(n);
    if (![...r.getClientRects()].some(b=>b.width && b.height)) continue;
    const declared=e.closest('[data-content-origin]')?.getAttribute('data-content-origin');
    const key=declared==='ai-generated'?'ai':declared==='human-authored'?'human':'unknown';
    counts[key]+=(n.textContent.match(/[\\p{L}\\p{N}]+/gu)||[]).length;
  }
  return {counts,complete:true};
}"""


def fixture_swatch(page):
    # Read a single rendered pixel at the known swatch center. A one-pixel
    # PNG scanline has no previous pixel or row, so every filter is identity.
    box = page.locator(IMAGE).bounding_box()
    if not box:
        return None
    x, y = int(box["x"] + box["width"]/2), int(box["y"] + box["height"]/2)
    png = page.screenshot(clip={"x":x,"y":y,"width":1,"height":1},scale="css")
    chunks = []
    offset = 8
    while offset < len(png):
        size = int.from_bytes(png[offset:offset+4],"big")
        if png[offset+4:offset+8] == b"IDAT":
            chunks.append(png[offset+8:offset+8+size])
        offset += size + 12
    rgb = zlib.decompress(b"".join(chunks))[1:4].hex()
    return {"reader":"center-pixel-rgb.v1","selector":IMAGE,"pixel":[x,y],
            "observed":"#"+rgb,"expected":"#2468ac","passed":rgb=="2468ac"}


class Evidence:
    def __init__(self, url, start):
        self.url = url
        self.start = start
        self.supported = url in (BOOK, FIXTURE, PARTIAL)
        self.first = {}
        self.last = []

    def sample(self, page):
        snap = page.evaluate(SAMPLE, {"facts":FACTS if self.supported else [], "image":IMAGE if self.supported else None})
        now = round((monotonic()-self.start)*1000, 1)
        for key in ("picture","productPicture","altMatches","structured"):
            if snap[key]:
                self.first.setdefault(key,now)
        self.last = snap["matches"]
        for fact, matched in zip(FACTS,self.last):
            if matched:
                self.first.setdefault(fact[0],now)

    def finish(self, page):
        self.sample(page)
        facts = []
        for (label,selector,value), passed in zip(FACTS,self.last):
            citation = {"selector":selector,"url":self.url,"verifiedText":value} if passed else None
            if citation and selector == "tr":
                citation["rowHeader"] = "UPC" if label=="Product identifier" else "Product Type"
            facts.append(dict(label=label,passed=passed,firstSeenMs=self.first.get(label),citation=citation))
        times = [f["firstSeenMs"] for f in facts if f["firstSeenMs"] is not None]
        origin = page.evaluate(PROVENANCE)
        total = sum(origin["counts"].values())
        origin["visibleWords"] = total
        origin["declaredAIShare"] = round(100*origin["counts"]["ai"]/total,1) if total and origin["complete"] else None
        hits = sum(f["passed"] for f in facts)
        visual = fixture_swatch(page) if self.url in (FIXTURE, PARTIAL) and "productPicture" in self.first else None
        if visual is not None:
            visual["verifiedAtMs"] = round((monotonic()-self.start)*1000,1)
        return dict(protocol="product-evidence.v1",measuredAt=datetime.now(timezone.utc).isoformat(),visualCheck=visual,facts=facts,understanding=round(100*hits/len(facts)) if facts else None,
                    complete=hits==len(facts) if facts else None,firstEvidenceMs=min(times,default=None),
                    firstPictureMs=self.first.get("picture"),firstProductPictureMs=self.first.get("productPicture"),
                    firstVerifiedAltMs=self.first.get("altMatches"),firstStructuredNameMs=self.first.get("structured"),
                    productImageSelector=IMAGE if self.supported else None,provenance=origin)
