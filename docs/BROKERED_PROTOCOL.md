# Brokered measurement protocol

The experimental brokered collector renders three fresh contexts in a network-disabled Linux container. A bounded parent process supplies approved same-origin responses over pipes. The report includes only numeric measurements from public content. The transport has no ambient cookies, proxy settings or credentials, and performs TLS verification with the original hostname. Unsupported resources and incomplete collection reduce confidence. Brokered results currently use a distinct protocol identity from fixture-dom-0.1.

## Outstanding public release gates

* Preserve target response security headers and cache semantics through the browser bridge, and prove redirect semantics.
* Qualify an independent outbound filter for the networked broker itself. The renderer's network namespace denies direct outbound traffic.
* Verify all AWS atomic checks and evidence associations, readiness censoring, per-run request and byte cutoffs and real encoded transfer accounting.
* Authenticate hosted clients, scope report access and quotas, enforce expiry, and verify credit-only hosting before publishing.

The development worker and broker are callable independently. The dashboard remains restricted to its fixture allowlist.
The local IPv4 gateway, selected security header forwarding, HTTP response byte accounting and public dashboard qualification now ship under experimental protocol 0.2. See LOCAL_PUBLIC.md and IMPLEMENTATION_STATUS.md for current results. Hosted use, cross-origin collection and full atomic-check fidelity remain open.
