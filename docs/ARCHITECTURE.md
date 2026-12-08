# Architecture

The loopback HTTP service owns SQLite history and admits a single job at a time. The browser UI submits a URL, polls the job and displays the persisted report. The server uses SQLite WAL for concurrent history reads and a bounded lock wait. Job creation releases the admission slot on storage or thread-start failure.

Offline fixtures pass through collector.py and scoring.py. Public input uses public_worker.py to allocate a separate pinned gateway for each permitted origin. supervisor.py communicates with the isolated browser over pipes. broker.py authorizes a fetch before the gateway opens a connection; response metadata, body and measured bytes travel together. live.py collects three cold contexts and public_scoring.py combines their observations. agent_trace.py records a bounded timeline and the result of the deterministic reader trial.

The two scoring profiles have different costs and acceptance criteria. The protocol ID travels with each report and the server rejects cross-version or cross-browser comparisons. The dashboard keeps historical JSON exports readable across revisions.
