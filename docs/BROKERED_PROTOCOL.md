# Public measurement protocol

The current public protocol is brokered-dom-experimental-0.3. Every run starts with the submitted URL, checks robots policy, follows eligible document redirects and opens a fresh Chromium context. Approved HTTPS www aliases have separate pinned gateways. All requests across the job share a 20 MiB body budget, 300-request limit and 120-second deadline. HTML responses are capped at 6 MiB, other responses at 2 MiB.

Readiness uses 250 ms polling over a 20-second observation window with 4x CPU slowdown. Two qualifying samples need at least 0.95 Jaccard overlap of case-folded whitespace-delimited text tokens and identical ordered heading and button signatures. APS timings begin before the initial broker fetch. Browser navigation and paint timings use the browser clock. The network is unshaped.

Reported transfer values include HTTP response bytes from completed resource fetches and their redirect chain. An injected reader that cannot measure bytes yields an unknown transfer value. The local runner retains shared audit-wide budgets and rechecks the original entry origin for each run.

The worker forwards selected security headers. It does not implement general cross-origin browsing, complete subresource redirect handling, authenticated sessions or response-cache emulation. See LOCAL_PUBLIC.md for running the worker and SCORING_METHODOLOGY.md for interpretation.
