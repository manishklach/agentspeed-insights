# Run the local public-URL scanner

Docker Desktop must be running Linux containers. Install Python 3.11 and run these commands from the AgentSpeed directory in PowerShell:

```powershell
python -m pip install -r requirements.txt
python -m playwright install chromium
docker build -f Dockerfile.worker -t agentspeed-worker:dev .
docker build -f Dockerfile.gateway -t agentspeed-gateway:dev .
python verify_isolation.py
$env:AGENTSPEED_TEST_PUBLIC="1"
python -m unittest -v
$env:AGENTSPEED_PUBLIC="1"
python server.py
```

Open http://127.0.0.1:8765. Analyze https://example.com/ to exercise the public worker. Each submission launches two temporary containers. The gateway pins an eligible IPv4 address and port, installs default-deny IPv4 and IPv6 OUTPUT rules, drops privileges, and verifies loopback denial. The Chromium container uses a separate network namespace with direct egress disabled. The broker restricts requests to the original origin, honors its supported robots policy, and enforces request, byte and duration budgets. The dashboard permits one active job. The local service requires a matching loopback Host and Origin for submissions.

The local server is single-user. Public URLs refer to the pages it can measure. The dashboard binds to loopback. Scan history persists in audits.sqlite after containers exit. The optional live smoke test reads example.com. The ordinary regression suite uses bundled fixtures.

## Measurement boundaries

A single-origin run may partially observe sites that require CDNs, cross-origin redirects, sign-in or unsupported encodings. A blocked resource suppresses the headline. Inspect coverage, reasons, per-run values, structural checks, normalizing endpoints and recommendations in the export. Interaction latency is inapplicable because the public collector does not perform actions. Three separate contexts share one browser. Token estimates use the versioned word/punctuation tokenizer. Browser timings include the local broker overhead. Results are experimental, with no empirical calibration or certification.

The current gateway requires IPv4. Both IP families are screened during DNS admission. The gateway pins the original connection address and validates the original hostname during TLS. API clients receive sanitized error states. Free-credit EC2 hosting requires separate verified billing and authentication. Local testing uses no cloud instance.

