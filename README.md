# AgentSpeed Insights

For a local end-to-end scan of a public URL, follow [the public worker setup and verification instructions](docs/LOCAL_PUBLIC.md). The fixture-only workflow below also runs on machines without Docker.

Run a local, controlled comparison of webpage variants. This development edition implements the fixture-dom-0.1 protocol. APS and AWS measure a subset of the proposed AWPS registry. No subscription or API key is required.

From this directory with Python 3.11:

```powershell
python -m pip install -r requirements.txt
python -m playwright install chromium
python server.py
```

Open http://127.0.0.1:8765. Analyze the semantic fixture, then the unlabeled fixture. Select the first as the baseline and compare their accessible-name measurements. The JSON export includes all three runs, the HTML, DOM, accessibility nodes and metric inputs. Stop with Ctrl+C. The SQLite file sits alongside the server. Use one server process per database.

Run the browser regression suite with `python -m unittest -v`.

## Local API

GET /v1/protocols lists eligible URLs. POST /v1/audits accepts a JSON object with one url field and returns 202 with auditId. Send the local dashboard Origin header. Poll GET /v1/audits/{id} for running, completed or failed. Append /report or /export to retrieve JSON. GET /v1/audits lists recent jobs. GET /v1/compare?baseline={id}&candidate={id} returns candidate minus baseline in raw metric units. A concurrent submission returns 429. Unregistered URLs return 403.

## Code

fixtures.py owns immutable pages. collector.py owns Chromium. scoring.py transforms saved observations. server.py manages the local API and SQLite. index.html, app.js and style.css implement the dashboard. The docs directory records design decisions, scoring, status and outstanding gates.

