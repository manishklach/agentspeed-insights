# Engineering decisions

Use Python 3.11, the pinned Playwright binding, a loopback stdlib HTTP server, vanilla browser JavaScript and SQLite for the single-user lab. This avoids running PostgreSQL, Redis and a separate frontend build for one active audit. Docker is required for the opt-in public worker; the original fixture-only milestone preceded its availability. A multi-user deployment would require a separate architecture and authorization decision.

Version the public and fixture protocols separately because their timing environments and metric registries differ. Keep the raw observation, normalized metric and aggregate score available for review. Use SPEC.md as the proposal, with SCORING_METHODOLOGY.md and BROKERED_PROTOCOL.md describing implemented behavior.

Retain the multiset overlap and tokenizer version specified for the public registry. Optional declaration checks remain diagnostic. Weights remain provisional until independently verified tasks, matched pages and a held-out corpus provide evidence for a change.

