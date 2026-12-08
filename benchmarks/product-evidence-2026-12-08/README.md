# Can an agent read this product?

The deterministic reader visited the Books to Scrape listing for *A Light in the Attic* in three cold Chromium contexts. The benchmark asks it to identify the book, quote its price and currency, read the stock count, and verify the UPC and product type. Each correct field earns 20 points. The stock and price are demo data. [Product page](https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html)

| Run | Understanding /100 | First verified fact (s) | First image (s) | First cover image (s) | Verified image alt text (s) | Verified structured name (s) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 100 | 18.44 | 18.44 | 18.44 | 18.44 | Unobserved |
| 2 | 100 | 17.29 | 17.29 | 17.29 | 17.29 | Unobserved |
| 3 | 100 | 17.84 | 17.84 | 17.84 | 17.84 | Unobserved |

All three runs verified the same five facts. The reader could answer a price-and-stock question with DOM evidence. The matched alt text identifies the book. The public benchmark does not infer what is depicted on the cover. Times are first observations from the start of the brokered run and include collection overhead. The first poll can already contain several kinds of evidence.

In every run, all 256 counted visible words had unknown authorship. The publisher-declared AI share was 0%. The actual AI-written share was unassessed. This is one dated sample for future comparison.

On the paired offline fixture the displayed quantity differs from the reference. All three runs scored 80/100 and marked the task incomplete. The fixture also exercises a known-color screenshot check and explicit AI and human text declarations. [Public report and traces](audit.json) · [Partial fixture evidence](partial-fixture.json)
