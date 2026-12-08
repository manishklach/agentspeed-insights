# Current limitations

AgentSpeed is a local, single-user measurement lab. A public URL is an eligible target for a local worker. The API binds to loopback and trusts local clients. Sharing that API would require authentication, authorization, quotas, artifact expiry and operational monitoring.

| Area | Supported today | Interpretation limit |
| --- | --- | --- |
| Collection | Fresh Chromium contexts, three sequential observations, bounded read-only network access | Contexts share a browser and host. Network shaping is absent. Public timings include gateway overhead. |
| Egress | IPv4 destination pinning, same-origin requests, narrowly scoped HTTPS www aliases, robots policy checks | Third-party resources, IPv6-only sites and unsupported responses can prevent a complete observation. Redirected subresources can be withheld. |
| Measurement | Separate fixture and public protocols, AX and DOM heuristics, provisional weighted scores | Protocols cannot be compared across versions. Weights and thresholds lack corpus calibration and holdout validation. |
| Agent trials | A deterministic heading-selection trial, per-run traces and an independent visible-heading check | A single task cannot predict general task completion, model token usage or external agent reliability. Interrupted jobs have no full trace. |
| Storage | Local SQLite audit history and JSON export | Reports have no automatic expiry. Controlled fixtures include raw DOM and AX data. Public reports retain bounded event and measurement data. |
| Trust | Non-root sandboxed renderer, separate network gateway, restricted browser API access | Software isolation does not attest that worker-produced measurements are truthful. A compromised host is outside the trust boundary. |
